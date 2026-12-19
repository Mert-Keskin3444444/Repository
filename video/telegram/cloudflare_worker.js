/**
 * Mert Engine — 7/24 Ücretsiz Cloudflare Worker Telegram Webhook Botu
 * PC ve RunPod tamamen kapalıyken bile telefondan çalışır.
 *
 * Gerekli Gizli Değişkenler (wrangler secret put):
 *   TELEGRAM_BOT_TOKEN
 *   TELEGRAM_USER_ID
 *   RUNPOD_API_KEY
 *   RUNPOD_POD_ID (opsiyonel, varsayılan: fw1rvzdzx1grxk)
 */

const RUNPOD_GQL = "https://api.runpod.io/graphql";
const DEFAULT_POD_ID = "fw1rvzdzx1grxk";
const A40_HOURLY = 0.59;
const GITHUB_REPO = "Mert-Keskin3444444/Repository";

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
    const cmd = parts[0].toLowerCase().split("@")[0];
    const podId = parts[1] || env.RUNPOD_POD_ID || DEFAULT_POD_ID;

    try {
      if (cmd === "/start" || cmd === "/yardim" || cmd === "/help") {
        await tgSend(
          env.TELEGRAM_BOT_TOKEN,
          chatId,
          [
            "Mert Engine 7/24 Bulut Kumanda",
            "/durum — RunPod bakiye ve tüm podlar",
            "/bakiye — Kalan bakiye ve A40 saat hesabı",
            "/fiyat — A40 saatlik / günlük maliyet özeti",
            "/ac [pod_id] — Pod'u başlat (GPU açılır)",
            "/kapat [pod_id] — Pod'u durdur ($0/saat)",
            "/hepsinikapat — Çalışan TÜM podları durdur",
            "/link [pod_id] — Video indirme HTTP linki",
            "/repo — GitHub son commit durumu",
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
          const icon = p.desiredStatus === "RUNNING" ? "🟢" : "⚪";
          lines.push(`${icon} ${p.name} (${p.id}): ${p.desiredStatus}`);
        }
        await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, lines.join("\n"));
      } else if (cmd === "/bakiye") {
        const d = await runpodGql(env.RUNPOD_API_KEY, "{ myself { clientBalance } }");
        const bal = Number(d?.data?.myself?.clientBalance || 0);
        const hrs = (bal / A40_HOURLY).toFixed(1);
        await tgSend(
          env.TELEGRAM_BOT_TOKEN,
          chatId,
          `💰 Bakiye: $${bal.toFixed(2)}\n⏱ Tahmini kalan A40 süresi: ~${hrs} saat ($${A40_HOURLY}/saat)`
        );
      } else if (cmd === "/fiyat") {
        await tgSend(
          env.TELEGRAM_BOT_TOKEN,
          chatId,
          [
            `NVIDIA A40 (48 GB) Maliyet:`,
            `- Saatlik: $${A40_HOURLY.toFixed(2)}`,
            `- 24 saat: $${(A40_HOURLY * 24).toFixed(2)}`,
            `- 1 dk Shorts (~15-20 dk render): ~$0.15 - $0.20`,
          ].join("\n")
        );
      } else if (cmd === "/ac") {
        const d = await runpodGql(
          env.RUNPOD_API_KEY,
          "mutation($id: String!) { podResume(input: { podId: $id, gpuCount: 1 }) { id desiredStatus } }",
          { id: podId }
        );
        const st = d?.data?.podResume?.desiredStatus || "UNKNOWN";
        await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, `🟢 Pod başlatıldı (${podId}): ${st}`);
      } else if (cmd === "/kapat") {
        const d = await runpodGql(
          env.RUNPOD_API_KEY,
          "mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }",
          { id: podId }
        );
        const st = d?.data?.podStop?.desiredStatus || "UNKNOWN";
        await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, `⚪ Pod durduruldu (${podId}): ${st} ($0/saat)`);
      } else if (cmd === "/hepsinikapat") {
        const d = await runpodGql(
          env.RUNPOD_API_KEY,
          "{ myself { pods { id name desiredStatus } } }"
        );
        const running = (d?.data?.myself?.pods || []).filter((p) => p.desiredStatus === "RUNNING");
        if (running.length === 0) {
          await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, "Zaten çalışan pod yok ($0/saat).");
        } else {
          const stopped = [];
          for (const p of running) {
            await runpodGql(
              env.RUNPOD_API_KEY,
              "mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }",
              { id: p.id }
            );
            stopped.push(`${p.name} (${p.id})`);
          }
          await tgSend(
            env.TELEGRAM_BOT_TOKEN,
            chatId,
            `🛑 Tüm çalışan podlar durduruldu ($0/saat):\n- ${stopped.join("\n- ")}`
          );
        }
      } else if (cmd === "/link") {
        await tgSend(
          env.TELEGRAM_BOT_TOKEN,
          chatId,
          `Video indirme sunucusu:\nhttps://${podId}-8080.proxy.runpod.net/`
        );
      } else if (cmd === "/repo") {
        const res = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/commits?per_page=3`, {
          headers: { "User-Agent": "MertEngineBot" },
        });
        const commits = await res.json();
        if (Array.isArray(commits) && commits.length > 0) {
          const lines = [`📦 ${GITHUB_REPO} (son 3 commit):`];
          for (const c of commits) {
            const sha = String(c.sha || "").slice(0, 7);
            const msgLine = String(c.commit?.message || "").split("\n")[0];
            lines.push(`- ${sha}: ${msgLine}`);
          }
          await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, lines.join("\n"));
        } else {
          await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, `GitHub bilgisi alınamadı: https://github.com/${GITHUB_REPO}`);
        }
      } else {
        await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, "Bilinmeyen komut. /yardim yaz.");
      }
    } catch (err) {
      await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, `Hata: ${err?.message || err}`);
    }

    return new Response("ok", { status: 200 });
  },
};
