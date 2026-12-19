/**
 * Mert Engine — 7/24 Ücretsiz Cloudflare Worker Telegram Webhook Botu
 * PC ve RunPod tamamen kapalıyken bile telefondan tek tık butonlarla çalışır.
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

const PANEL_KEYBOARD = {
  inline_keyboard: [
    [
      { text: "🖥 Podlar (Aç/Kapat)", callback_data: "/podlar" },
      { text: "⚡ Özet", callback_data: "/ozet" },
    ],
    [
      { text: "📊 Durum", callback_data: "/durum" },
      { text: "💰 Bakiye", callback_data: "/bakiye" },
      { text: "💸 Fiyat", callback_data: "/fiyat" },
    ],
    [
      { text: "🛑 Hepsini Kapat", callback_data: "/hepsinikapat" },
      { text: "🔗 Video Linki", callback_data: "/link" },
    ],
    [
      { text: "📦 GitHub Son", callback_data: "/repo" },
      { text: "🏓 Ping", callback_data: "/ping" },
    ],
  ],
};

async function tgCall(token, method, payload) {
  await fetch(`https://api.telegram.org/bot${token}/${method}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

async function tgSend(token, chatId, text, replyMarkup = null) {
  const payload = { chat_id: chatId, text: String(text).slice(0, 4000) };
  if (replyMarkup) payload.reply_markup = replyMarkup;
  await tgCall(token, "sendMessage", payload);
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

async function sendPodToggleMenu(env, chatId, headerText = "") {
  const d = await runpodGql(
    env.RUNPOD_API_KEY,
    "{ myself { clientBalance pods { id name desiredStatus } } }"
  );
  const me = d?.data?.myself || {};
  const bal = Number(me.clientBalance || 0).toFixed(2);
  const pods = me.pods || [];

  const rows = [];
  for (const p of pods) {
    const isRunning = p.desiredStatus === "RUNNING";
    const label = isRunning
      ? `🟢 ${p.name} (${p.id.slice(0, 6)}) → Kapat`
      : `⚪ ${p.name} (${p.id.slice(0, 6)}) → Aç`;
    const action = isRunning ? `/kapat ${p.id}` : `/ac ${p.id}`;
    rows.push([{ text: label, callback_data: action }]);
  }
  rows.push([
    { text: "🔄 Yenile", callback_data: "/podlar" },
    { text: "🛑 Hepsini Kapat", callback_data: "/hepsinikapat" },
  ]);
  rows.push([{ text: "⬅ Ana Panel", callback_data: "/panel" }]);

  const title = [
    headerText,
    `💰 RunPod Bakiye: $${bal}`,
    "Dokun → Pod tek tıkla açılsın / kapansın:",
  ]
    .filter(Boolean)
    .join("\n");

  await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, title, { inline_keyboard: rows });
}

async function runCommand(cmdText, env, chatId) {
  const t0 = Date.now();
  const parts = cmdText.trim().split(/\s+/);
  const cmd = parts[0].toLowerCase().split("@")[0];
  const podId = parts[1] || env.RUNPOD_POD_ID || DEFAULT_POD_ID;

  if (cmd === "/start" || cmd === "/yardim" || cmd === "/help" || cmd === "/panel") {
    await tgSend(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      [
        "⚡ Mert Engine 7/24 Bulut Kumanda",
        "Butonlara dokun veya komut yaz:",
        "/podlar — Canlı pod listesi (tek tık Aç/Kapat)",
        "/ozet — Bakiye + Pod + GitHub tek özet",
        "/durum — Tüm podlar ve bakiye",
        "/bakiye — Kalan A40 saati",
        "/ac [pod_id] — Pod'u başlat",
        "/kapat [pod_id] — Pod'u durdur ($0/saat)",
        "/hepsinikapat — Acil fren (tümünü durdur)",
        "/link [pod_id] — Video indirme linki",
        "/repo — Son 3 GitHub commit",
        "/fiyat — A40 maliyet özeti",
        "/ping — Bulut hız testi",
      ].join("\n"),
      PANEL_KEYBOARD
    );
    return;
  }

  if (cmd === "/podlar") {
    await sendPodToggleMenu(env, chatId);
    return;
  }

  if (cmd === "/ping") {
    await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, `🏓 Pong! Bulut yanıt: ${Date.now() - t0} ms`);
    return;
  }

  if (cmd === "/durum") {
    const d = await runpodGql(
      env.RUNPOD_API_KEY,
      "{ myself { clientBalance pods { id name desiredStatus } } }"
    );
    const me = d?.data?.myself || {};
    const bal = Number(me.clientBalance || 0).toFixed(2);
    const lines = [`📊 RunPod Bakiye: $${bal}`];
    for (const p of me.pods || []) {
      const icon = p.desiredStatus === "RUNNING" ? "🟢" : "⚪";
      lines.push(`${icon} ${p.name} (${p.id}): ${p.desiredStatus}`);
    }
    await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, lines.join("\n"));
    return;
  }

  if (cmd === "/bakiye") {
    const d = await runpodGql(env.RUNPOD_API_KEY, "{ myself { clientBalance } }");
    const bal = Number(d?.data?.myself?.clientBalance || 0);
    const hrs = (bal / A40_HOURLY).toFixed(1);
    await tgSend(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      `💰 Bakiye: $${bal.toFixed(2)}\n⏱ Tahmini kalan A40 süresi: ~${hrs} saat ($${A40_HOURLY}/saat)`
    );
    return;
  }

  if (cmd === "/ozet") {
    const [rpData, ghRes] = await Promise.all([
      runpodGql(env.RUNPOD_API_KEY, "{ myself { clientBalance pods { id name desiredStatus } } }"),
      fetch(`https://api.github.com/repos/${GITHUB_REPO}/commits?per_page=1`, {
        headers: { "User-Agent": "MertEngineBot" },
      }).then((r) => r.json()).catch(() => []),
    ]);
    const me = rpData?.data?.myself || {};
    const bal = Number(me.clientBalance || 0);
    const pods = me.pods || [];
    const running = pods.filter((p) => p.desiredStatus === "RUNNING").length;
    const hrs = (bal / A40_HOURLY).toFixed(1);
    const lastCommit = Array.isArray(ghRes) && ghRes[0]
      ? `${String(ghRes[0].sha).slice(0, 7)} — ${String(ghRes[0].commit?.message || "").split("\n")[0]}`
      : "alınamadı";
    await tgSend(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      [
        "⚡ MERT ENGINE ANLIK ÖZET",
        `💰 Bakiye: $${bal.toFixed(2)} (~${hrs} saat A40)`,
        `🖥 Aktif Pod: ${running} / ${pods.length}`,
        `📦 Son Commit: ${lastCommit}`,
        `⏱ Yanıt: ${Date.now() - t0} ms`,
      ].join("\n"),
      PANEL_KEYBOARD
    );
    return;
  }

  if (cmd === "/fiyat") {
    await tgSend(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      [
        "💸 NVIDIA A40 (48 GB) Maliyet:",
        `- Saatlik: $${A40_HOURLY.toFixed(2)}`,
        `- 24 saat: $${(A40_HOURLY * 24).toFixed(2)}`,
        `- 1 dk Shorts (~15-20 dk render): ~$0.15 - $0.20`,
      ].join("\n")
    );
    return;
  }

  if (cmd === "/ac") {
    const d = await runpodGql(
      env.RUNPOD_API_KEY,
      "mutation($id: String!) { podResume(input: { podId: $id, gpuCount: 1 }) { id desiredStatus } }",
      { id: podId }
    );
    const st = d?.data?.podResume?.desiredStatus || "UNKNOWN";
    await sendPodToggleMenu(env, chatId, `🟢 Pod başlatıldı (${podId}): ${st}`);
    return;
  }

  if (cmd === "/kapat") {
    const d = await runpodGql(
      env.RUNPOD_API_KEY,
      "mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }",
      { id: podId }
    );
    const st = d?.data?.podStop?.desiredStatus || "UNKNOWN";
    await sendPodToggleMenu(env, chatId, `⚪ Pod durduruldu (${podId}): ${st} ($0/saat)`);
    return;
  }

  if (cmd === "/hepsinikapat") {
    const d = await runpodGql(
      env.RUNPOD_API_KEY,
      "{ myself { pods { id name desiredStatus } } }"
    );
    const running = (d?.data?.myself?.pods || []).filter((p) => p.desiredStatus === "RUNNING");
    if (running.length === 0) {
      await sendPodToggleMenu(env, chatId, "Zaten çalışan pod yok ($0/saat).");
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
      await sendPodToggleMenu(
        env,
        chatId,
        `🛑 Tüm çalışan podlar durduruldu ($0/saat): ${stopped.join(", ")}`
      );
    }
    return;
  }

  if (cmd === "/link") {
    await tgSend(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      `🔗 Video indirme sunucusu:\nhttps://${podId}-8080.proxy.runpod.net/`
    );
    return;
  }

  if (cmd === "/repo") {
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
      await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, `GitHub: https://github.com/${GITHUB_REPO}`);
    }
    return;
  }

  await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, "Bilinmeyen komut. /panel yazıp butonlara dokun.");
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

    const cb = update?.callback_query;
    const msg = cb?.message || update?.message;
    const chatId = msg?.chat?.id;
    const senderId = String((cb?.from || msg?.from)?.id ?? "");
    const text = String(cb?.data || msg?.text || "").trim();

    if (cb?.id) {
      await tgCall(env.TELEGRAM_BOT_TOKEN, "answerCallbackQuery", { callback_query_id: cb.id });
    }
    if (!chatId || !text) {
      return new Response("ok", { status: 200 });
    }
    if (senderId !== String(env.TELEGRAM_USER_ID)) {
      await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, "Yetkisiz erişim.");
      return new Response("ok", { status: 200 });
    }

    try {
      await runCommand(text, env, chatId);
    } catch (err) {
      await tgSend(env.TELEGRAM_BOT_TOKEN, chatId, `Hata: ${err?.message || err}`);
    }
    return new Response("ok", { status: 200 });
  },
};
