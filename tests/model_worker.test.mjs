// Groq ve Cloudflare ücretsiz modelleri birkaç ayda bir kaldırıyor: bot yerine yenisini kendi bulmalı.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { cfSor, enYakin, groqSor, modelDurumu, vekilleriUnut } from "../video/telegram/model.js";

const QWEN = "qwen/qwen3.8-27b";
const LISTE = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "whisper-large-v3-turbo", "qwen/qwen4-32b", "meta-llama/llama-5-70b-instruct", "openai/gpt-oss-safeguard-20b", "groq/compound", "qwen/qwen4-1.7b"].map((id, i) => ({ id, created: i, context_window: 131072, active: true }));

beforeEach(vekilleriUnut);

function ortam({ kalkan = [QWEN], liste = LISTE, tanimaz = {}, kv = {} } = {}) {
  const store = new Map(Object.entries(kv));
  const istek = [];
  const env = {
    GROQ_API_KEY: "G", DIS_ISTEK: { n: 0 },
    CHAT_MEMORY: { get: async (k) => (store.has(k) ? JSON.parse(store.get(k)) : null), put: async (k, v) => void store.set(k, v) },
  };
  globalThis.fetch = async (url, init) => {
    assert.equal(init.headers.Authorization, "Bearer G");
    if (String(url).endsWith("/models")) {
      istek.push("liste");
      return Response.json({ data: liste });
    }
    const g = JSON.parse(init.body);
    istek.push(g.model);
    if (kalkan.includes(g.model)) return Response.json({ error: { message: `The model \`${g.model}\` has been decommissioned and is no longer supported.`, type: "invalid_request_error", code: "model_decommissioned" } }, { status: 400 });
    const fazla = (tanimaz[g.model] || []).find((k) => k in g);
    if (fazla) return Response.json({ error: { message: `\`${fazla}\` is not supported with this model`, type: "invalid_request_error" } }, { status: 400 });
    return Response.json({ choices: [{ message: { content: `<think>uzun uzun</think>\n{"yazan":"${g.model}"}` } }] });
  };
  return { env, store, istek, sor: (model = QWEN) => groqSor(env, { model, messages: [], reasoning_effort: "none", response_format: { type: "json_object" } }, 5000) };
}

test("kaldırılan modelin yerine aynı ailenin yenisi geçer, sonraki istek doğrudan ona gider ve kayıt kalır", async () => {
  const b = ortam();
  const { d, vekil } = await b.sor();
  assert.equal(vekil, "qwen/qwen4-32b");
  assert.equal(d.choices[0].message.content, '{"yazan":"qwen/qwen4-32b"}'); // vekilin düşüncesi yanıta karışmaz
  await b.sor();
  assert.deepEqual(b.istek, [QWEN, "liste", "qwen/qwen4-32b", "qwen/qwen4-32b"]);
  assert.equal(b.env.DIS_ISTEK.n, 4); // yazarın dış istek sayacı hepsini görür
  // Yeni açılan Worker listeyi yeniden okumaz, kayıttan bulur.
  vekilleriUnut();
  b.istek.length = 0;
  await b.sor();
  assert.deepEqual(b.istek, [QWEN, "qwen/qwen4-32b"]);
  assert.deepEqual(await modelDurumu(b.env, LISTE), [{ model: QWEN, yerine: "qwen/qwen4-32b" }]);
});

test("vekilin bilmediği ayar çıkarılır ve hatırlanır", async () => {
  const b = ortam({ tanimaz: { "qwen/qwen4-32b": ["reasoning_effort", "response_format"] } });
  assert.equal((await b.sor()).r.status, 200);
  b.istek.length = 0;
  await b.sor();
  assert.deepEqual(b.istek, ["qwen/qwen4-32b"]);
  assert.deepEqual(JSON.parse(b.store.get("model_vekil"))[QWEN].cikar, ["reasoning_effort", "response_format"]);
});

test("vekil de kaldırılırsa sıradaki bulunur; uygun model yoksa hata olduğu gibi döner, liste her istekte okunmaz", async () => {
  const b = ortam({ kalkan: [QWEN, "qwen/qwen4-32b"] });
  assert.equal((await b.sor()).vekil, "meta-llama/llama-5-70b-instruct");

  vekilleriUnut();
  const bos = ortam({ liste: LISTE.slice(0, 3) });
  assert.equal((await bos.sor()).r.status, 400);
  await bos.sor();
  assert.deepEqual(bos.istek, [QWEN, "liste", QWEN]);
});

test("dolan hak, geçici hata ve çalışan model vekil aratmaz", async () => {
  const b = ortam({ kalkan: [] });
  assert.equal((await b.sor()).vekil, undefined);
  for (const [durum, mesaj] of [[429, "Rate limit reached for model `x`: Limit 8000, Used 5007"], [503, "over capacity"], [400, "Failed to generate JSON"], [401, "Invalid API Key"]]) {
    globalThis.fetch = async (url) => (assert.ok(!String(url).endsWith("/models")), Response.json({ error: { message: mesaj } }, { status: durum }));
    assert.equal((await b.sor()).r.status, durum);
  }
});

test("vekil seçimi: aile, sonra boy; ses, koruma ve çok küçük model seçilmez", () => {
  assert.equal(enYakin("openai/gpt-oss-120b", [...LISTE, { id: "openai/gpt-oss-2-200b" }], ["openai/gpt-oss-20b"]), "openai/gpt-oss-2-200b");
  assert.equal(enYakin("openai/gpt-oss-120b", LISTE, ["openai/gpt-oss-20b"]), "meta-llama/llama-5-70b-instruct");
  assert.equal(enYakin(QWEN, [{ id: "whisper-large-v3" }, { id: "qwen/qwen4-1.7b" }, { id: "x/guard-30b" }, { id: "x/kisa-30b", context_window: 8192 }]), null);
  assert.equal(enYakin(QWEN, [{ id: "moonshotai/kimi-k3" }]), "moonshotai/kimi-k3"); // boyu adında yazmayan model de olur
});

test("Workers AI modeli kalkarsa güncel listeden yenisi en sade istekle denenir; dolan günlük hak vekil aratmaz", async () => {
  const GEMMA = "@cf/google/gemma-4-26b-a4b-it";
  const { env } = ortam();
  const cagri = [];
  env.AI = {
    run: async (model, g) => {
      cagri.push([model, Object.keys(g).join()]);
      if (model === GEMMA) throw new Error(`5028: ${GEMMA} was deprecated on 2027-02-01.`);
      return { response: "{}" };
    },
    models: async () => [{ name: "@cf/baai/bge-m3" }, { name: "@cf/google/gemma-5-27b-it" }, { name: "@cf/zai-org/glm-5.3" }],
  };
  const sor = () => cfSor(env, GEMMA, { messages: [], chat_template_kwargs: {} }, { messages: [] });
  assert.equal((await sor()).vekil, "@cf/google/gemma-5-27b-it");
  await sor();
  assert.deepEqual(cagri, [[GEMMA, "messages,chat_template_kwargs"], ["@cf/google/gemma-5-27b-it", "messages"], ["@cf/google/gemma-5-27b-it", "messages"]]);

  vekilleriUnut();
  env.AI.run = async () => { throw new Error("3036: You have used up your daily free allocation of 10,000 neurons."); };
  env.AI.models = async () => assert.fail("liste okunmamalı");
  await assert.rejects(sor, /daily free allocation/);
});
