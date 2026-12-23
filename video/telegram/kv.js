/**
 * Cloudflare KV aynı anahtara saniyede en çok 1 yazma kabul eder, fazlasında put() 429 fırlatır. Tek mesajda birkaç iş
 * ya da hızlı art arda düğme basışı kuyruğu yarım bırakmasın: 429'da kısa bekleyip yeniden dener, başka hatayı saklamaz.
 */
const BEKLE_MS = 1100;
const DENEME = 4;

async function sabirla(yaz) {
  for (let i = 1; ; i++) {
    try {
      return await yaz();
    } catch (h) {
      if (i >= DENEME || !/\b429\b/.test(String(h?.message || h))) throw h;
      await new Promise((r) => setTimeout(r, BEKLE_MS));
    }
  }
}

export function dayanikliKv(env) {
  const kv = env.CHAT_MEMORY;
  if (!kv) return env;
  return { ...env, CHAT_MEMORY: { get: (...a) => kv.get(...a), put: (...a) => sabirla(() => kv.put(...a)), delete: (...a) => sabirla(() => kv.delete(...a)) } };
}
