/**
 * Mert Engine — 7/24 Ücretsiz Cloudflare Worker Telegram Uygulama Paneli
 * Kategorili, yerinde güncellenen (editMessageText) tek mesajlı kumanda.
 */

const RUNPOD_GQL = "https://api.runpod.io/graphql";
const DEFAULT_POD_ID = "fw1rvzdzx1grxk";
const A40_HOURLY = 0.59;
const GITHUB_REPO = "Mert-Keskin3444444/Repository";

const MAIN_MENU = {
  inline_keyboard: [
    [
      { text: "🖥 Podlar", callback_data: "/podlar" },
      { text: "💰 Finans", callback_data: "/kat_finans" },
    ],
    [
      { text: "📦 Sistem", callback_data: "/kat_sistem" },
      { text: "⚡ Özet", callback_data: "/ozet" },
    ],
  ],
};

const FINANCE_MENU = {
  inline_keyboard: [
    [
      { text: "💰 Bakiye", callback_data: "/bakiye" },
      { text: "💸 A40 Fiyat", callback_data: "/fiyat" },
    ],
    [{ text: "⬅ Ana Menü", callback_data: "/panel" }],
  ],
};

const SYSTEM_MENU = {
  inline_keyboard: [
    [
      { text: "📦 GitHub Son", callback_data: "/repo" },
      { text: "🔗 Video Linki", callback_data: "/link" },
    ],
    [
      { text: "🏓 Ping", callback_data: "/ping" },
      { text: "⬅ Ana Menü", callback_data: "/panel" },
    ],
  ],
};

const BACK_MENU = {
  inline_keyboard: [[{ text: "⬅ Ana Menü", callback_data: "/panel" }]],
};

async function tgCall(token, method, payload) {
  const res = await fetch(`https://api.telegram.org/bot${token}/${method}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return res.json().catch(() => ({}));
}

async function tgRender(token, chatId, messageId, text, replyMarkup = null) {
  const body = {
    chat_id: chatId,
    text: String(text).slice(0, 4000),
  };
  if (replyMarkup) body.reply_markup = replyMarkup;
  if (messageId) {
    const r = await tgCall(token, "editMessageText", { ...body, message_id: messageId });
    if (r && r.ok) return;
  }
  await tgCall(token, "sendMessage", body);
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

async function renderPodMenu(env, chatId, messageId, header = "") {
  const d = await runpodGql(
    env.RUNPOD_API_KEY,
    "{ myself { clientBalance pods { id name desiredStatus } } }"
  );
  const me = d?.data?.myself || {};
  const bal = Number(me.clientBalance || 0).toFixed(2);
  const pods = me.pods || [];
  const running = pods.filter((p) => p.desiredStatus === "RUNNING").length;

  const rows = pods.map((p) => {
    const isRun = p.desiredStatus === "RUNNING";
    return [
      {
        text: isRun
          ? `🟢 ${p.name} (${p.id.slice(0, 6)}) → Kapat`
          : `⚪ ${p.name} (${p.id.slice(0, 6)}) → Aç`,
        callback_data: isRun ? `/kapat ${p.id}` : `/ac ${p.id}`,
      },
    ];
  });
  rows.push([
    { text: "🔄 Yenile", callback_data: "/podlar" },
    { text: "🛑 Hepsini Kapat", callback_data: "/hepsinikapat" },
  ]);
  rows.push([{ text: "⬅ Ana Menü", callback_data: "/panel" }]);

  const text = [
    header,
    `🖥 PODLAR (${running}/${pods.length} açık) | 💰 $${bal}`,
    "Tek tıkla aç veya kapat:",
  ]
    .filter(Boolean)
    .join("\n");

  await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, text, { inline_keyboard: rows });
}

async function runCommand(cmdText, env, chatId, messageId) {
  const t0 = Date.now();
  const parts = cmdText.trim().split(/\s+/);
  const cmd = parts[0].toLowerCase().split("@")[0];
  const podId = parts[1] || env.RUNPOD_POD_ID || DEFAULT_POD_ID;

  if (cmd === "/start" || cmd === "/yardim" || cmd === "/help" || cmd === "/panel") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      "⚡ Mert Engine — 7/24 Kumanda\nKategori seç:",
      MAIN_MENU
    );
    return;
  }

  if (cmd === "/kat_finans") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      "💰 Finans & Maliyet\nBir işlem seç:",
      FINANCE_MENU
    );
    return;
  }

  if (cmd === "/kat_sistem") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      "📦 Sistem & Bağlantılar\nBir işlem seç:",
      SYSTEM_MENU
    );
    return;
  }

  if (cmd === "/podlar" || cmd === "/durum") {
    await renderPodMenu(env, chatId, messageId);
    return;
  }

  if (cmd === "/ping") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      `🏓 Pong! Bulut yanıt: ${Date.now() - t0} ms`,
      SYSTEM_MENU
    );
    return;
  }

  if (cmd === "/bakiye") {
    const d = await runpodGql(env.RUNPOD_API_KEY, "{ myself { clientBalance } }");
    const bal = Number(d?.data?.myself?.clientBalance || 0);
    const hrs = (bal / A40_HOURLY).toFixed(1);
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      `💰 Bakiye: $${bal.toFixed(2)}\n⏱ Kalan A40: ~${hrs} saat ($${A40_HOURLY}/saat)`,
      FINANCE_MENU
    );
    return;
  }

  if (cmd === "/fiyat") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      [
        "💸 NVIDIA A40 (48 GB):",
        `• Saatlik: $${A40_HOURLY.toFixed(2)}`,
        `• 24 saat: $${(A40_HOURLY * 24).toFixed(2)}`,
        `• 1 dk Shorts: ~$0.15–$0.20`,
      ].join("\n"),
      FINANCE_MENU
    );
    return;
  }

  if (cmd === "/ozet") {
    const [rpData, ghRes] = await Promise.all([
      runpodGql(env.RUNPOD_API_KEY, "{ myself { clientBalance pods { id name desiredStatus } } }"),
      fetch(`https://api.github.com/repos/${GITHUB_REPO}/commits?per_page=1`, {
        headers: { "User-Agent": "MertEngineBot" },
      })
        .then((r) => r.json())
        .catch(() => []),
    ]);
    const me = rpData?.data?.myself || {};
    const bal = Number(me.clientBalance || 0);
    const pods = me.pods || [];
    const running = pods.filter((p) => p.desiredStatus === "RUNNING").length;
    const hrs = (bal / A40_HOURLY).toFixed(1);
    const last =
      Array.isArray(ghRes) && ghRes[0]
        ? `${String(ghRes[0].sha).slice(0, 7)} — ${String(ghRes[0].commit?.message || "").split("\n")[0]}`
        : "alınamadı";
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      [
        "⚡ ANLIK ÖZET",
        `💰 $${bal.toFixed(2)} (~${hrs} sa A40)`,
        `🖥 Aktif Pod: ${running}/${pods.length}`,
        `📦 ${last}`,
        `⏱ ${Date.now() - t0} ms`,
      ].join("\n"),
      MAIN_MENU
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
    await renderPodMenu(env, chatId, messageId, `🟢 Açıldı (${podId.slice(0, 6)}): ${st}`);
    return;
  }

  if (cmd === "/kapat") {
    const d = await runpodGql(
      env.RUNPOD_API_KEY,
      "mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }",
      { id: podId }
    );
    const st = d?.data?.podStop?.desiredStatus || "UNKNOWN";
    await renderPodMenu(env, chatId, messageId, `⚪ Durduruldu (${podId.slice(0, 6)}): ${st}`);
    return;
  }

  if (cmd === "/hepsinikapat") {
    const d = await runpodGql(
      env.RUNPOD_API_KEY,
      "{ myself { pods { id name desiredStatus } } }"
    );
    const running = (d?.data?.myself?.pods || []).filter((p) => p.desiredStatus === "RUNNING");
    for (const p of running) {
      await runpodGql(
        env.RUNPOD_API_KEY,
        "mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }",
        { id: p.id }
      );
    }
    const note = running.length
      ? `🛑 ${running.length} pod durduruldu ($0/saat)`
      : "Zaten çalışan pod yok ($0/saat).";
    await renderPodMenu(env, chatId, messageId, note);
    return;
  }

  if (cmd === "/link") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      `🔗 Video Sunucusu:\nhttps://${podId}-8080.proxy.runpod.net/`,
      SYSTEM_MENU
    );
    return;
  }

  if (cmd === "/repo") {
    const res = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/commits?per_page=3`, {
      headers: { "User-Agent": "MertEngineBot" },
    });
    const commits = await res.json();
    const lines = [`📦 ${GITHUB_REPO}:`];
    if (Array.isArray(commits) && commits.length > 0) {
      for (const c of commits) {
        lines.push(`• ${String(c.sha || "").slice(0, 7)}: ${String(c.commit?.message || "").split("\n")[0]}`);
      }
    } else {
      lines.push(`https://github.com/${GITHUB_REPO}`);
    }
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, lines.join("\n"), SYSTEM_MENU);
    return;
  }

  await tgRender(
    env.TELEGRAM_BOT_TOKEN,
    chatId,
    messageId,
    "Kategori seç:",
    BACK_MENU
  );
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
    const messageId = cb ? msg?.message_id : null;
    const senderId = String((cb?.from || msg?.from)?.id ?? "");
    const text = String(cb?.data || msg?.text || "").trim();

    if (cb?.id) {
      await tgCall(env.TELEGRAM_BOT_TOKEN, "answerCallbackQuery", { callback_query_id: cb.id });
    }
    if (!chatId || !text) {
      return new Response("ok", { status: 200 });
    }
    if (senderId !== String(env.TELEGRAM_USER_ID)) {
      await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: chatId, text: "Yetkisiz erişim." });
      return new Response("ok", { status: 200 });
    }

    try {
      await runCommand(text, env, chatId, messageId);
    } catch (err) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, `Hata: ${err?.message || err}`, MAIN_MENU);
    }
    return new Response("ok", { status: 200 });
  },
};
