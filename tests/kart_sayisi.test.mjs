// Üretim podunun kart sayısı: gerçek Worker, KART_SAYISI değiştirilmiş geçici kopya, sahte Telegram/RunPod.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";
import { fileURLToPath } from "node:url";

const KAYNAK = fileURLToPath(new URL("../video/telegram", import.meta.url));
const ANAHTAR = createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex");
const STOK = "There are no longer any instances available with the requested specifications. Please refresh and try again.";
const kopyalar = [];
after(() => kopyalar.forEach((k) => rmSync(k, { recursive: true, force: true })));

async function workerYukle(kart) {
  const kok = mkdtempSync(join(tmpdir(), "kart-"));
  kopyalar.push(kok);
  cpSync(KAYNAK, kok, { recursive: true });
  writeFileSync(join(kok, "package.json"), '{"type":"module"}');
  const panel = readFileSync(join(kok, "panel.js"), "utf8");
  const yeni = panel.replace(/export const KART_SAYISI = \d+;/, `export const KART_SAYISI = ${kart};`);
  assert.match(yeni, new RegExp(`KART_SAYISI = ${kart};`));
  writeFileSync(join(kok, "panel.js"), yeni);
  return (await import(join(kok, "cloudflare_worker.js"))).default;
}
const W = { 1: await workerYukle(1), 3: await workerYukle(3) };

/** ac(kart) ve surdur(kart): başarıda true, yoksa RunPod'un hata metni. */
async function dokun(worker, data, { pods = [], ac = () => true, surdur = () => STOK, kez = 1 } = {}) {
  const store = new Map();
  const istek = [];
  const mesaj = [];
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const g = typeof init.body === "string" ? JSON.parse(init.body) : {};
    await new Promise((r) => setTimeout(r, 5));
    if (url.includes("api.telegram.org")) {
      if (g.text) mesaj.push(g.text);
      return Response.json({ ok: true, result: { message_id: 900 } });
    }
    if (!url.includes("runpod.io")) throw new Error("beklenmeyen istek: " + url);
    const cevap = (ad, sonuc, pod) => Response.json(sonuc === true ? { data: { [ad]: pod } } : { errors: [{ message: sonuc }], data: { [ad]: null } });
    if (g.query.includes("podFindAndDeploy")) {
      const { gpuCount, env } = g.variables.input;
      istek.push(["ac", gpuCount, env.find((e) => e.key === "MERT_GPU_HOURLY_USD")?.value]);
      return cevap("podFindAndDeployOnDemand", ac(gpuCount), { id: "yeni1", name: "mert-engine-a40-auto", desiredStatus: "RUNNING" });
    }
    if (g.query.includes("podResume")) {
      istek.push(["surdur", g.variables.kart]);
      return cevap("podResume", surdur(g.variables.kart), { id: g.variables.id, desiredStatus: "RUNNING" });
    }
    return Response.json({ data: { myself: { clientBalance: 10, pods } } });
  };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  const bir = async () => {
    let is;
    const body = JSON.stringify({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } });
    await worker.fetch(new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": ANAHTAR }, body }), env, { waitUntil: (p) => (is = p) });
    await is;
  };
  await Promise.all(Array.from({ length: kez }, bir));
  return { istek, mesaj: mesaj.join("\n") };
}
const eski = (gpuCount) => ({ id: "eski7", name: "mert-engine-a40-auto", desiredStatus: "EXITED", gpuCount });

test("stok varsa istenen sayı tek istekte açılır; ücret mesajda ve podda kart sayısıyla çarpılır", async () => {
  const { istek, mesaj } = await dokun(W[3], "/ac");
  assert.deepEqual(istek, [["ac", 3, "1.77"]]);
  assert.match(mesaj, /3 kart • \$1\.77\/saat/);
});

test("stok yoksa 3, 2, 1 diye iner ve açılan sayının ücretini yazar", async () => {
  const { istek, mesaj } = await dokun(W[3], "/ac", { ac: (k) => k === 1 || STOK });
  assert.deepEqual(istek, [["ac", 3, "1.77"], ["ac", 2, "1.18"], ["ac", 1, "0.59"]]);
  assert.match(mesaj, /1 kart • \$0\.59\/saat \(3 kart boş değildi\)/);
});

test("stok dışı hatada ikinci istek atılmaz: pod açılmış olabilir", async () => {
  const { istek, mesaj } = await dokun(W[3], "/ac", { ac: () => "Something went wrong. Please try again later." });
  assert.deepEqual(istek, [["ac", 3, "1.77"]]);
  assert.match(mesaj, /açılamadı/);
});

test("açık pod varken yeni pod istenmez, çift basış tek pod açar", async () => {
  const acik = { ...eski(1), desiredStatus: "RUNNING" };
  assert.deepEqual((await dokun(W[3], "/ac", { pods: [acik] })).istek, []);
  assert.equal((await dokun(W[3], "/ac", { kez: 2 })).istek.length, 1);
});

test("duran pod yeterli kartlıysa sürdürülür, az kartlıysa yenisi açılır", async () => {
  assert.deepEqual((await dokun(W[3], "/ac", { pods: [eski(3)], surdur: () => true })).istek, [["surdur", 3]]);
  assert.deepEqual((await dokun(W[3], "/ac", { pods: [eski(1)], surdur: () => true })).istek, [["ac", 3, "1.77"]]);
  assert.deepEqual((await dokun(W[3], "/ac eski7", { pods: [eski(2)], surdur: () => true })).istek, [["surdur", 2]]);
});

test("başka kart tipinde çoklu kart ve A40 ücreti kullanılmaz", async () => {
  assert.deepEqual((await dokun(W[3], "/olustur_pod NVIDIA L4")).istek, [["ac", 1, undefined]]);
});

test("sayı 1 iken tek kart istenir, stok yoksa yeniden denenmez", async () => {
  assert.deepEqual((await dokun(W[1], "/ac", { ac: () => STOK })).istek, [["ac", 1, "0.59"]]);
  assert.deepEqual((await dokun(W[1], "/ac", { pods: [eski(1)], surdur: () => true })).istek, [["surdur", 1]]);
});
