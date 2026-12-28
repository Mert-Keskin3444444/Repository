/**
 * Yapay zekâ modeli çağrıları ve kaldırılan modelin vekili.
 *
 * Groq ücretsiz modelleri birkaç ayda bir kaldırıyor (llama-3.3-70b Ağustos, qwen3.6-27b Eylül 2026) ve yenisini koduna yazacak biri her zaman
 * bulunmaz. "Bu model artık yok" yanıtı gelince güncel liste okunur, aynı ailenin en yakın boydaki yeni modeli denenir ve kayda geçer
 * ("model_vekil"): bot senaryo yazmayı, sohbeti ve ses çözmeyi sürdürür.
 */
export const GROQ = "https://api.groq.com/openai/v1";
const KAYIT = "model_vekil";
const KAYIT_MS = 3 * 86400000; // sonra listeye yeniden bakılır: daha iyisi gelmiş olabilir
const BOS_MS = 600000; // yerine geçecek model yokken her istekte liste okunmasın
/** Kodda adı geçen Groq modelleri: biri kalkınca sırada zaten ötekiler var, vekil bunların dışından aranır. */
export const GROQ_MODELLER = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"];
const GROQ_KALKTI = /decommissioned|model_not_found|does not exist|no longer (?:available|supported)|terms acceptance|model_permission/i;
// Hata numaraları: developers.cloudflare.com/workers-ai/platform/errors
const CF_KALKTI = /^(?:\w*Error: )*(?:5007|5028|3042|5035|5018|3041)\b|no such model|was deprecated on/i;
const YAZMAZ = /whisper|tts|orpheus|speech|audio|guard|embed|rerank|bge|compound|coder|lora|ocr|m2m|translat|flux|vision-only/i;

const bellek = new Map(); // model → { id, cikar } ya da { yok: zaman }
/** Yalnız testler için: her test temiz bellekle başlasın. */
export const vekilleriUnut = () => bellek.clear();

const boy = (id) => Number(String(id).match(/(\d+(?:\.\d+)?)b\b/i)?.[1]) || 0;
const aile = (id) => String(id).split("/").at(-1).match(/^[a-z]+(?:-[a-z]+)*/i)?.[0].toLowerCase() || "";
const saticisi = (id) => String(id).split("/").at(-2) || "";

/** liste: [{ id, created, context_window }]. Çok küçük model yazmaz sayılır: sıradaki bilinen model ondan iyidir. */
export function enYakin(model, liste, olmaz = []) {
  const eski = boy(model) || 30;
  const puan = (x) => (saticisi(x.id) === saticisi(model) ? 2 : 0) + (aile(x.id) === aile(model) ? 3 : 0) - Math.abs(Math.log2((boy(x.id) || eski / 2) / eski));
  return liste
    .filter((x) => x?.id && x.id !== model && !olmaz.includes(x.id) && !YAZMAZ.test(x.id) && x.active !== false && !(x.context_window < 16000) && !(boy(x.id) && boy(x.id) < Math.min(eski / 4, 14)))
    .sort((a, b) => puan(b) - puan(a) || (b.created || 0) - (a.created || 0))[0]?.id || null;
}

const kayitOku = async (env) => (await env.CHAT_MEMORY?.get(KAYIT, { type: "json" }).catch(() => null)) || {};

/** Kaldırılmış modelin yerine geçecek olan. liste: güncel modelleri veren işlev; denenen: az önce o da yok çıkan vekil. */
async function vekilBul(env, model, liste, denenen = "") {
  const b = bellek.get(model);
  if (b?.id && b.id !== denenen) return b;
  if (b?.yok && Date.now() - b.yok < BOS_MS) return null;
  const kayit = await kayitOku(env);
  let y = kayit[model];
  if (!y || y.id === denenen || Date.now() - y.ts > KAYIT_MS) {
    const id = enYakin(model, await liste().catch(() => []), [...GROQ_MODELLER, denenen]);
    if (!id) {
      bellek.set(model, { yok: Date.now() });
      return null;
    }
    y = { id, cikar: y?.id === id ? y.cikar : [], ts: Date.now() };
    await env.CHAT_MEMORY?.put(KAYIT, JSON.stringify({ ...(await kayitOku(env)), [model]: y })).catch(() => {});
  }
  bellek.set(model, y);
  return y;
}

const uyarla = (govde, y) => Object.fromEntries(Object.entries({ ...govde, model: y.id }).filter(([k]) => !y.cikar.includes(k)));
// Vekil düşünen bir model olabilir: düşüncesi yanıta karışmasın.
const dusuncesiz = (d) => {
  const m = d?.choices?.[0]?.message;
  if (typeof m?.content === "string") m.content = m.content.replace(/^\s*<think>[\s\S]*?<\/think>\s*/, "");
  return d;
};

/** Groq sohbet isteği. Yanıt { r, d, vekil }: r HTTP yanıtı, d gövdesi, vekil başka model yanıtladıysa onun adı. Ağ hatası fırlatılır. */
export async function groqSor(env, govde, ms) {
  const bitis = Date.now() + ms;
  const gonder = async (g) => {
    if (env.DIS_ISTEK) env.DIS_ISTEK.n++;
    const r = await fetch(`${GROQ}/chat/completions`, {
      method: "POST",
      signal: AbortSignal.timeout(Math.max(1000, bitis - Date.now())),
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${env.GROQ_API_KEY}` },
      body: JSON.stringify(g),
    });
    return { r, d: await r.json() };
  };
  const kalkti = ({ r, d }) => r.ok === false && [400, 403, 404, 410].includes(r.status) && GROQ_KALKTI.test(`${d?.error?.code} ${d?.error?.message}`);
  const liste = async () => {
    if (env.DIS_ISTEK) env.DIS_ISTEK.n++;
    const r = await fetch(`${GROQ}/models`, { signal: AbortSignal.timeout(6000), headers: { Authorization: `Bearer ${env.GROQ_API_KEY}` } });
    return (await r.json())?.data || [];
  };
  let y = bellek.get(govde.model);
  if (!y?.id) {
    const s = await gonder(govde);
    if (!kalkti(s)) return s;
    y = await vekilBul(env, govde.model, liste);
    if (!y) return s;
  }
  let s;
  for (let i = 0; i < 4; i++) {
    s = await gonder(uyarla(govde, y));
    if (kalkti(s)) {
      const yeni = await vekilBul(env, govde.model, liste, y.id);
      if (!yeni) break;
      y = yeni;
      continue;
    }
    // Yeni model her ayarı bilmeyebilir ("reasoning_effort is not supported with this model"): ayar çıkarılır ve hatırlanır.
    const fazla = s.r.status === 400 && ["reasoning_effort", "response_format", "max_completion_tokens"].find((k) => k in govde && !y.cikar.includes(k) && String(s.d?.error?.message).includes(k));
    if (!fazla) break;
    y.cikar = [...y.cikar, fazla];
    await env.CHAT_MEMORY?.put(KAYIT, JSON.stringify({ ...(await kayitOku(env)), [govde.model]: y })).catch(() => {});
  }
  return { ...s, d: dusuncesiz(s.d), vekil: y.id };
}

/** Workers AI çağrısı; kaldırılan modelin yerine güncel listeden yenisi, en sade istekle denenir. Yanıt { d, vekil }. */
export async function cfSor(env, model, govde, sade) {
  let y = bellek.get(model);
  if (!y?.id) {
    try {
      return { d: await env.AI.run(model, govde) };
    } catch (h) {
      if (!CF_KALKTI.test(String(h?.message || h))) throw h;
      const liste = async () => ((await env.AI.models({ task: "Text Generation", per_page: 100 })) || []).map((x) => ({ id: x.name }));
      y = await vekilBul(env, model, liste);
      if (!y) throw h;
    }
  }
  return { d: await env.AI.run(y.id, sade), vekil: y.id };
}

/** Sistem ekranı için: güncel listede olmayan modeller ve onların yerine geçenler. */
export async function modelDurumu(env, liste) {
  const kayit = await kayitOku(env);
  const yok = GROQ_MODELLER.filter((m) => liste.length && !liste.some((x) => x.id === m && x.active !== false));
  return [...new Set([...yok, ...Object.keys(kayit).filter((m) => m.startsWith("@cf/"))])].map((m) => ({ model: m, yerine: kayit[m]?.id || null }));
}
