/**
 * Mert Engine — 7/24 Ücretsiz Cloudflare Worker Telegram Webhook Botu
 * PC ve RunPod tamamen kapalıyken bile telefondan /durum, /ac, /kapat çalışır.
 *
 * Gerekli Gizli Değişkenler (wrangler secret put):
 *   TELEGRAM_BOT_TOKEN
 *   TELEGRAM_USER_ID
 *   RUNPOD_API_KEY
 *   RUNPOD_POD_ID (opsiyonel, varsayılan: fw1rvzdzx1grxk)
 */

const RUNPOD_GQL = "https://api.runpod.io/graphql";
const DEFAULT_POD_ID = "fw1rvzdzx1grxk";

async function tgSend(token, chatId, text) {
  await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: chatId, text: String(text).slice(0, 4000) }),
  });
}

async function runpodGql(apiKey, query, variables = null) {
  const body = variables ? { query, variables } : { query };
  const res = await fetch(`${RUNPOD_GQL}?api_key=${encodeURIComponent(apiKey)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return res.json();
}

export default {
  async fetch(request, env) {
    if (request.method !== "POST") {
      return new Response("Mert Engine Telegram Worker OK", { status: 200 });
    }
    let update;
    try {
      update = await request.json();
    } catch {
      return new Response("bad json", { status: 400 });
    }

    const msg = update?.message;
    const chatId = msg?.chat?.id;
    const senderId = String(msg?.from?.id ?? "");
    const text = String(msg?.text ?? "").trim();

    if (!chatId || !text) {
      return new Response("ok", { status: 200 });
    }
    if (senderId !== String(env.TELEGRAM_USER_ID)) {
      await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, "Yetkisiz erişim.");
      return new Response("ok", { status: 200 });
    }

    const parts = text.split(/\s+/);
    const cmd = parts[0].toLowerCase();
    const podId = parts[1] || env.RUNPOD_POD_ID || DEFAULT_POD_ID;

    try {
      if (cmd === "/start" || cmd === "/yardim" || cmd === "/help") {
        await tgSend(
          env.TELEGRAM_BOT_TOKEN,
          chatId,
          [
            "Mert Engine 7/24 Bulut Kumanda",
            "/durum — RunPod bakiye ve pod durumu",
            "/ac [pod_id] — Pod'u başlat (GPU açılır)",
            "/kapat [pod_id] — Pod'u durdur ($0/saat)",
            "/yardim — Bu menü",
          ].join("\n")
        );
      } else if (cmd === "/durum") {
        const d = await runpodGql(
          env.RUNPOD_API_KEY,
          "{ myself { clientBalance pods { id name desiredStatus } } }"
        );
        const me = d?.data?.myself || {};
        const bal = Number(me.clientBalance || 0).toFixed(2);
        const lines = [`RunPod Bakiye: $${bal}`];
        for (const p of me.pods || []) {
          lines.push(`- ${p.name} (${p.id}): ${p.desiredStatus}`);
        }
        await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, lines.join("\n"));
      } else if (cmd === "/ac") {
        const d = await runpodGql(
          env.RUNPOD_API_KEY,
          "mutation($id: String!) { podResume(input: { podId: $id, gpuCount: 1 }) { id desiredStatus } }",
          { id: podId }
        );
        const st = d?.data?.podResume?.desiredStatus || "UNKNOWN";
        await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, `Pod başlatıldı (${podId}): ${st}`);
      } else if (cmd === "/kapat") {
        const d = await runpodGql(
          env.RUNPOD_API_KEY,
          "mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }",
          { id: podId }
        );
        const st = d?.data?.podStop?.desiredStatus || "UNKNOWN";
        await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, `Pod durduruldu (${podId}): ${st} ($0/saat)`);
      } else {
        await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, "Bilinmeyen komut. /yardim yaz.");
      }
    } catch (err) {
      await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, `Hata: ${err?.message || err}`);
    }

    return new Response("ok", { status: 200 });
  },
};
