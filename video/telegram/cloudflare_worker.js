/**
 * Mert Engine â€” 7/24 Ãœcretsiz Cloudflare Worker Telegram Uygulama Paneli
 * Kategorili, yerinde gÃ¼ncellenen (editMessageText) tek mesajlÄ± kumanda.
 */

const RUNPOD_GQL = "https://api.runpod.io/graphql";
const DEFAULT_POD_ID = "fw1rvzdzx1grxk";
const A40_HOURLY = 0.59;
const GITHUB_REPO = "Mert-Keskin3444444/Repository";

const MAIN_MENU = {
  inline_keyboard: [
    [
      { text: "ğŸ–¥ Podlar", callback_data: "/podlar" },
      { text: "ğŸ’¾ Depolama", callback_data: "/depolama" },
    ],
    [
      { text: "ğŸ¬ Video Ãœret", callback_data: "/kat_video" },
      { text: "ğŸ“º YouTube", callback_data: "/kat_yt" },
    ],
    [
      { text: "ğŸ’° Finans", callback_data: "/kat_finans" },
      { text: "ğŸ“¦ Sistem", callback_data: "/kat_sistem" },
    ],
    [
      { text: "âš¡ AnlÄ±k Ã–zet", callback_data: "/ozet" },
      { text: "ğŸ“– TÃ¼m Ã–zellikler", callback_data: "/yardim" },
    ],
  ],
};

const VIDEO_MENU = {
  inline_keyboard: [
    [
      { text: "ğŸª„ Sihirbazla Ãœret (AI)", callback_data: "/uret_sihirbaz" },
      { text: "ğŸ­ Oto-Fabrika", callback_data: "/otofabrika" },
    ],
    [
      { text: "ğŸ¥ Video Motoru", callback_data: "/video_durum" },
      { text: "ğŸ“‹ Ãœretim KuyruÄŸu", callback_data: "/uret_liste" },
    ],
    [
      { text: "ğŸš€ YayÄ±n Modu", callback_data: "/yayin_mod" },
      { text: "ğŸ”— Video Linki", callback_data: "/link" },
    ],
    [
      { text: "ğŸ–¥ Podlar", callback_data: "/podlar" },
      { text: "â¬… Ana MenÃ¼", callback_data: "/panel" },
    ],
  ],
};

const FINANCE_MENU = {
  inline_keyboard: [
    [
      { text: "ğŸ’° Bakiye", callback_data: "/bakiye" },
      { text: "ğŸ’¸ GPU FiyatlarÄ±", callback_data: "/gpulist" },
    ],
    [{ text: "â¬… Ana MenÃ¼", callback_data: "/panel" }],
  ],
};

const SYSTEM_MENU = {
  inline_keyboard: [
    [
      { text: "ğŸ“ˆ Kanal", callback_data: "/kanal" },
      { text: "ğŸ¬ Ãœretim KuyruÄŸu", callback_data: "/uret_liste" },
    ],
    [
      { text: "ğŸ”¬ Ar-Ge Radar", callback_data: "/arge" },
      { text: "ğŸ“¦ GitHub Son", callback_data: "/repo" },
    ],
    [
      { text: "ğŸ”— Video Linki", callback_data: "/link" },
      { text: "ğŸ¥ Video Motoru", callback_data: "/video_durum" },
    ],
    [
      { text: "ğŸ“– TÃ¼m Ã–zellikler", callback_data: "/yardim" },
      { text: "ğŸ“ Ping", callback_data: "/ping" },
    ],
    [{ text: "â¬… Ana MenÃ¼", callback_data: "/panel" }],
  ],
};

const BACK_MENU = {
  inline_keyboard: [[{ text: "â¬… Ana MenÃ¼", callback_data: "/panel" }]],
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
    "{ myself { clientBalance pods { id name desiredStatus machine { gpuDisplayName } } } }"
  );
  const me = d?.data?.myself || {};
  const bal = Number(me.clientBalance || 0).toFixed(2);
  const pods = me.pods || [];
  const running = pods.filter((p) => p.desiredStatus === "RUNNING").length;

  const rows = pods.map((p) => {
    const isRun = p.desiredStatus === "RUNNING";
    const gpu = p.machine?.gpuDisplayName || "GPU";
    return [
      {
        text: isRun
          ? `ğŸŸ¢ ${p.name} â€¢ ${gpu} â†’ Kapat`
          : `âšª ${p.name} â€¢ ${gpu} â†’ AÃ§`,
        callback_data: isRun ? `/kapat ${p.id}` : `/ac ${p.id}`,
      },
    ];
  });
  rows.push([
    { text: "ğŸª„ Video Ãœret (AI)", callback_data: "/uret_sihirbaz" },
    { text: "ğŸ¥ Video Motoru", callback_data: "/video_durum" },
  ]);
  rows.push([
    { text: "â• Yeni Pod AÃ§", callback_data: "/yeni_pod" },
    { text: "ğŸ—‘ Pod Sil", callback_data: "/sil_liste" },
  ]);
  rows.push([
    { text: "ğŸ’¸ GPU FiyatlarÄ±", callback_data: "/gpulist" },
    { text: "ğŸ”„ Yenile", callback_data: "/podlar" },
  ]);
  rows.push([
    { text: "ğŸ›‘ Hepsini Kapat", callback_data: "/hepsinikapat" },
    { text: "â¬… Ana MenÃ¼", callback_data: "/panel" },
  ]);

  const text = [
    header,
    `ğŸ–¥ PODLAR (${running}/${pods.length} aÃ§Ä±k) | ğŸ’° $${bal}`,
    "Dokun â†’ tek tÄ±kla aÃ§ veya kapat:",
  ]
    .filter(Boolean)
    .join("\n");

  await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, text, { inline_keyboard: rows });
}

async function renderGpuList(env, chatId, messageId) {
  const d = await runpodGql(
    env.RUNPOD_API_KEY,
    "{ gpuTypes { displayName memoryInGb communityPrice securePrice } }"
  );
  const wanted = ["A40", "RTX 4090", "RTX A6000", "L40S", "A100 PCIe", "H100"];
  const all = d?.data?.gpuTypes || [];
  const picked = all.filter((g) => wanted.some((w) => String(g.displayName || "").includes(w)));

  const lines = ["ğŸ’¸ CANLI RUNPOD GPU FÄ°YATLARI (saatlik):"];
  for (const g of picked.slice(0, 10)) {
    const p = g.securePrice || g.communityPrice;
    const priceStr = p ? `$${Number(p).toFixed(2)}/sa` : "â€”";
    lines.push(`â€¢ ${g.displayName} (${g.memoryInGb} GB): ${priceStr}`);
  }
  lines.push("");
  lines.push("Not: Mevcut 600 GB diskin CA-MTL-1 A40'a baÄŸlÄ±dÄ±r.");

  await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, lines.join("\n"), {
    inline_keyboard: [
      [
        { text: "ğŸ–¥ Podlar", callback_data: "/podlar" },
        { text: "ğŸ”„ Yenile", callback_data: "/gpulist" },
      ],
      [{ text: "â¬… Ana MenÃ¼", callback_data: "/panel" }],
    ],
  });
}

async function ytAccessToken(env) {
  if (!env.YOUTUBE_CLIENT_ID || !env.YOUTUBE_CLIENT_SECRET || !env.YOUTUBE_REFRESH_TOKEN) {
    return null;
  }
  try {
    const tr = await fetch("https://oauth2.googleapis.com/token", {
      method: "POST",
      signal: AbortSignal.timeout(6000),
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({
        client_id: env.YOUTUBE_CLIENT_ID,
        client_secret: env.YOUTUBE_CLIENT_SECRET,
        refresh_token: env.YOUTUBE_REFRESH_TOKEN,
        grant_type: "refresh_token",
      }),
    })
      .then((r) => r.json())
      .catch(() => ({}));
    return tr.access_token || null;
  } catch {
    return null;
  }
}

const YT_MENU = {
  inline_keyboard: [
    [
      { text: "ğŸ“ˆ Kanal", callback_data: "/kanal" },
      { text: "ğŸ¬ Son Videolar", callback_data: "/sonvideolar" },
    ],
    [
      { text: "ğŸ’¬ Yorumlar", callback_data: "/yorumlar" },
      { text: "ğŸŒ 8 Dilde Ã‡evir", callback_data: "/ceviri" },
    ],
    [
      { text: "ğŸš€ YayÄ±n Modu (Oto/Manuel)", callback_data: "/yayin_mod" },
      { text: "â¬… Ana MenÃ¼", callback_data: "/panel" },
    ],
  ],
};

async function runCommand(cmdText, env, chatId, messageId) {
  const t0 = Date.now();
  const parts = cmdText.trim().split(/\s+/);
  const cmd = parts[0].toLowerCase().split("@")[0];
  const podId = parts[1] || env.RUNPOD_POD_ID || DEFAULT_POD_ID;

  if (cmd === "/yardim" || cmd === "/help") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      [
        "ğŸ“– MERT ENGINE â€” TÃœM Ã–ZELLÄ°KLERÄ°M",
        "",
        "ğŸ–¥ RunPod Kontrol: /podlar â€¢ /ac â€¢ /kapat â€¢ /hepsinikapat â€¢ /yeni_pod â€¢ /sil_liste",
        "ğŸ’° Finans & Disk: /bakiye â€¢ /gpulist â€¢ /depolama â€¢ /link",
        "ğŸ“º YouTube (Kendi KanalÄ±n): /kanal â€¢ /sonvideolar â€¢ /yorumlar (AI yanÄ±t) â€¢ /ceviri (8 dilde global) â€¢ /yayin_mod (Oto/Manuel)",
        "ğŸ“Š YouTube (Herhangi Bir Kanal): kanal/video adÄ±nÄ± yaz â†’ canlÄ± abone, izlenme, beÄŸeni, yorum",
        "ğŸ‘ GÃ¶rsel Analiz & Wan 2.1: fotoÄŸraf at â†’ TÃ¼rkÃ§e teknik analiz + hazÄ±r Wan 2.1 Ä°ngilizce video promptu",
        "ğŸ™ Sesli Mesaj: ses kaydÄ± at â†’ Groq/Workers AI Whisper yazÄ±ya Ã§evirip Ã§alÄ±ÅŸtÄ±rÄ±r",
        "ğŸŒ CanlÄ± Ä°nternet Arama: /ara <soru> (veya dÃ¼z TÃ¼rkÃ§e sor)",
        "ğŸ¬ Video Ãœret & AI: /uret_sihirbaz â€¢ /otofabrika â€¢ /uret <konu> â€¢ /uret_liste â€¢ /senaryo â€¢ /video_durum â€¢ /unut",
        "ğŸ§¬ Otonom Evrim: /evrim <istek> â†’ PR aÃ§ + otomatik squash merge + otomatik Cloudflare deploy",
        "ğŸ›¡ï¸ Self-Heal NÃ¶betÃ§i: 15 dk cron'da kÄ±rmÄ±zÄ± dÃ¼ÅŸen GitHub Actions'Ä± otomatik tamir eder",
        "ğŸ“¦ Sistem: /arge â€¢ /repo â€¢ /ozet â€¢ /ping â€¢ /panel",
        "",
        "ğŸ’¡ Slash (/) olmadan normal TÃ¼rkÃ§e, kÄ±saltma veya devrik yazsan da anlarÄ±m!",
      ].join("\n"),
      MAIN_MENU
    );
    return;
  }

  if (cmd === "/start" || cmd === "/panel") {
    await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
      chat_id: chatId,
      text: "âš¡ HÄ±zlÄ± tuÅŸlar alt barda sabitlendi (yazmana bile gerek yok!):",
      reply_markup: {
        keyboard: [
          [{ text: "âš¡ Panel" }, { text: "ğŸ–¥ Podlar" }],
          [{ text: "ğŸ¬ Video Ãœret" }, { text: "ğŸ“‹ Kuyruk" }],
          [{ text: "ğŸ“º YouTube" }, { text: "ğŸ—‘ KuyruÄŸu Temizle" }],
        ],
        resize_keyboard: true,
        is_persistent: true,
      },
    });
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      "âš¡ Mert Engine â€” 7/24 Kumanda\nKategori seÃ§ (tÃ¼m komutlar iÃ§in /yardim):",
      MAIN_MENU
    );
    return;
  }

  if (cmd === "/kat_video") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      "ğŸ¬ Video Ãœretim & Motor\nBir iÅŸlem seÃ§ (ya da dÃ¼z TÃ¼rkÃ§e 'video Ã¼ret <konu>' yaz):",
      VIDEO_MENU
    );
    return;
  }

  if (cmd === "/kat_yt") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      "ğŸ“º YouTube YÃ¶netim & Analiz\nBir iÅŸlem seÃ§ (veya herhangi bir kanal adÄ±nÄ± dÃ¼z yaz):",
      YT_MENU
    );
    return;
  }

  if (cmd === "/kat_finans") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      "ğŸ’° Finans & GPU FiyatlarÄ±\nBir iÅŸlem seÃ§:",
      FINANCE_MENU
    );
    return;
  }

  if (cmd === "/kat_sistem") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      "ğŸ“¦ Sistem & BaÄŸlantÄ±lar\nBir iÅŸlem seÃ§:",
      SYSTEM_MENU
    );
    return;
  }

  if (cmd === "/yeni_pod") {
    const g = await runpodGql(
      env.RUNPOD_API_KEY,
      "{ gpuTypes { id displayName memoryInGb securePrice communityPrice } }"
    );
    const wanted = ["A40", "RTX 4090", "RTX A6000", "L40S", "A100 PCIe", "H100"];
    const picked = (g?.data?.gpuTypes || []).filter((x) =>
      wanted.some((w) => String(x.displayName || "").includes(w))
    );
    const rows = picked.slice(0, 6).map((x) => {
      const pr = x.securePrice || x.communityPrice;
      const ps = pr ? `$${Number(pr).toFixed(2)}/sa` : "â€”";
      return [
        {
          text: `${x.displayName} (${x.memoryInGb}GB) â€¢ ${ps}`,
          callback_data: `/onay_pod ${x.id}`,
        },
      ];
    });
    rows.push([{ text: "â¬… Podlara DÃ¶n", callback_data: "/podlar" }]);
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      "â• YENÄ° POD OLUÅTUR\nGPU seÃ§ (onay ekranÄ± aÃ§Ä±lÄ±r):",
      { inline_keyboard: rows }
    );
    return;
  }

  if (cmd === "/onay_pod") {
    const gpuTypeId = parts.slice(1).join(" ");
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      `âš ï¸ YENÄ° POD ONAYI\nGPU: ${gpuTypeId}\nDisk: mevcut 600 GB (esp5gmxb9r)\n\nBaÅŸlatÄ±lsÄ±n mÄ±?`,
      {
        inline_keyboard: [
          [
            { text: "âœ… Evet, AÃ§", callback_data: `/olustur_pod ${gpuTypeId}` },
            { text: "âŒ Ä°ptal", callback_data: "/podlar" },
          ],
        ],
      }
    );
    return;
  }

  if (cmd === "/olustur_pod") {
    const gpuTypeId = parts.slice(1).join(" ");
    const d = await runpodGql(
      env.RUNPOD_API_KEY,
      `mutation($input: PodFindAndDeployOnDemandInput!) {
        podFindAndDeployOnDemand(input: $input) { id name desiredStatus }
      }`,
      {
        input: {
          cloudType: "SECURE",
          gpuCount: 1,
          gpuTypeId,
          volumeInGb: 0,
          containerDiskInGb: 20,
          networkVolumeId: "esp5gmxb9r",
          name: "mert-engine-auto",
          imageName: "runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04",
          ports: "8080/http,19123/http",
        },
      }
    );
    const created = d?.data?.podFindAndDeployOnDemand;
    const errMsg = d?.errors?.[0]?.message;
    const note = created
      ? `âœ… Pod aÃ§Ä±ldÄ±: ${created.name} (${created.id}) â€” ${created.desiredStatus}`
      : `âŒ Pod aÃ§Ä±lamadÄ±: ${errMsg || "stok/bÃ¶lge uygun deÄŸil"}`;
    await renderPodMenu(env, chatId, messageId, note);
    return;
  }

  if (cmd === "/sil_liste") {
    const d = await runpodGql(
      env.RUNPOD_API_KEY,
      "{ myself { pods { id name desiredStatus } } }"
    );
    const pods = d?.data?.myself?.pods || [];
    const rows = pods.map((p) => [
      {
        text: `ğŸ—‘ ${p.name} (${p.id.slice(0, 6)}) â€¢ ${p.desiredStatus}`,
        callback_data: `/onay_sil ${p.id}`,
      },
    ]);
    rows.push([{ text: "â¬… Podlara DÃ¶n", callback_data: "/podlar" }]);
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      "ğŸ—‘ POD SÄ°L\n(600 GB esp5gmxb9r aÄŸ diskine DOKUNULMAZ, sadece pod konteyneri silinir):",
      { inline_keyboard: rows }
    );
    return;
  }

  if (cmd === "/onay_sil") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      `âš ï¸ SON ONAY: ${podId} podu kalÄ±cÄ± silinsin mi?\n(600 GB esp5gmxb9r aÄŸ diski gÃ¼vende kalÄ±r.)`,
      {
        inline_keyboard: [
          [
            { text: "âœ… Evet, Sil", callback_data: `/sil_pod ${podId}` },
            { text: "âŒ Ä°ptal", callback_data: "/sil_liste" },
          ],
        ],
      }
    );
    return;
  }

  if (cmd === "/sil_pod") {
    const d = await runpodGql(
      env.RUNPOD_API_KEY,
      "mutation($id: String!) { podTerminate(input: { podId: $id }) }",
      { id: podId }
    );
    const errMsg = d?.errors?.[0]?.message;
    const note = errMsg
      ? `âŒ Silinemedi (${podId}): ${errMsg}`
      : `ğŸ—‘ Pod silindi (${podId}). esp5gmxb9r diski korundu.`;
    await renderPodMenu(env, chatId, messageId, note);
    return;
  }

  if (cmd === "/podlar" || cmd === "/durum") {
    await renderPodMenu(env, chatId, messageId);
    return;
  }

  if (cmd === "/depolama") {
    const d = await runpodGql(
      env.RUNPOD_API_KEY,
      "{ myself { networkVolumes { id name size dataCenterId } pods { id name containerDiskInGb volumeInGb } } }"
    );
    const me = d?.data?.myself || {};
    const vols = me.networkVolumes || [];
    const pods = me.pods || [];
    const lines = ["ğŸ’¾ DEPOLAMA & DÄ°SKLER:"];
    for (const v of vols) {
      lines.push(`â€¢ AÄŸ Diski: ${v.name} (${v.id}) â€” ${v.size} GB @ ${v.dataCenterId}`);
    }
    if (!vols.length) lines.push("â€¢ AÄŸ diski bulunamadÄ±.");
    lines.push("");
    lines.push("Pod Diskleri:");
    for (const p of pods) {
      lines.push(`â€¢ ${p.name}: container ${p.containerDiskInGb || 0} GB | vol ${p.volumeInGb || 0} GB`);
    }
    lines.push("");
    lines.push("Not: Yeni 600 GB disk aÃ§ma; mevcut esp5gmxb9r diskini kullan.");
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, lines.join("\n"), {
      inline_keyboard: [
        [
          { text: "ğŸ–¥ Podlar", callback_data: "/podlar" },
          { text: "ğŸ”„ Yenile", callback_data: "/depolama" },
        ],
        [{ text: "â¬… Ana MenÃ¼", callback_data: "/panel" }],
      ],
    });
    return;
  }

  if (cmd === "/gpulist" || cmd === "/fiyat") {
    await renderGpuList(env, chatId, messageId);
    return;
  }

  if (cmd === "/ping") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      `ğŸ“ Pong! Bulut yanÄ±t: ${Date.now() - t0} ms`,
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
      `ğŸ’° Bakiye: $${bal.toFixed(2)}\nâ± Kalan A40: ~${hrs} saat ($${A40_HOURLY}/saat)`,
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
        ? `${String(ghRes[0].sha).slice(0, 7)} â€” ${String(ghRes[0].commit?.message || "").split("\n")[0]}`
        : "alÄ±namadÄ±";
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      [
        "âš¡ ANLIK Ã–ZET",
        `ğŸ’° $${bal.toFixed(2)} (~${hrs} sa A40)`,
        `ğŸ–¥ Aktif Pod: ${running}/${pods.length}`,
        `ğŸ“¦ ${last}`,
        `â± ${Date.now() - t0} ms`,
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
    await renderPodMenu(env, chatId, messageId, `ğŸŸ¢ AÃ§Ä±ldÄ± (${podId.slice(0, 6)}): ${st}`);
    return;
  }

  if (cmd === "/kapat") {
    const d = await runpodGql(
      env.RUNPOD_API_KEY,
      "mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }",
      { id: podId }
    );
    const st = d?.data?.podStop?.desiredStatus || "UNKNOWN";
    await renderPodMenu(env, chatId, messageId, `âšª Durduruldu (${podId.slice(0, 6)}): ${st}`);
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
      ? `ğŸ›‘ ${running.length} pod durduruldu ($0/saat)`
      : "Zaten Ã§alÄ±ÅŸan pod yok ($0/saat).";
    await renderPodMenu(env, chatId, messageId, note);
    return;
  }

  if (cmd === "/link") {
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      `ğŸ”— Video Sunucusu:\nhttps://${podId}-8080.proxy.runpod.net/`,
      SYSTEM_MENU
    );
    return;
  }

  if (cmd === "/video_durum") {
    const rp = await runpodGql(
      env.RUNPOD_API_KEY,
      "{ myself { pods { id name desiredStatus } } }"
    );
    const pods = rp?.data?.myself?.pods || [];
    const activePod =
      pods.find((p) => p.id === podId && p.desiredStatus === "RUNNING") ||
      pods.find((p) => p.desiredStatus === "RUNNING");
    const podObj = activePod || pods.find((p) => p.id === podId);
    const activePodId = podObj?.id || podId;
    const url = `https://${activePodId}-8080.proxy.runpod.net/`;
    const podRunning = podObj?.desiredStatus === "RUNNING";
    let online = false;
    let code = 0;
    let ms = 0;
    if (podRunning) {
      const tStart = Date.now();
      try {
        const r = await fetch(url, { method: "GET", signal: AbortSignal.timeout(5000) });
        code = r.status;
        online = r.status >= 200 && r.status < 400;
      } catch {
        online = false;
      }
      ms = Date.now() - tStart;
    }
    const statusLine = !podRunning
      ? `â€¢ Durum: âšª KAPALI (${podObj?.desiredStatus || "EXITED"} â€¢ $0/saat)`
      : online
      ? `â€¢ Durum: ğŸŸ¢ Ã‡EVRÄ°MÄ°Ã‡Ä° (HTTP ${code}, ${ms} ms)`
      : `â€¢ Durum: ğŸŸ¡ Pod aÃ§Ä±k ama video sunucusu yanÄ±t vermiyor (${code || "timeout"})`;
    const msgLines = [
      "ğŸ¥ MERT ENGINE VÄ°DEO MOTORU",
      `â€¢ Pod: ${podObj?.name ? `${podObj.name} (${podId})` : podId}`,
      statusLine,
      `â€¢ URL: ${url}`,
    ];
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, msgLines.join("\n"), {
      inline_keyboard: [
        [
          podRunning
            ? { text: "ğŸ›‘ Podu Kapat", callback_data: `/kapat ${podId}` }
            : { text: "ğŸŸ¢ Podu AÃ§", callback_data: `/ac ${podId}` },
          { text: "ğŸ”„ Yenile", callback_data: `/video_durum ${podId}` },
        ],
        [
          { text: "ğŸ¬ Ãœretim KuyruÄŸu", callback_data: "/uret_liste" },
          { text: "ğŸ–¥ Podlar", callback_data: "/podlar" },
        ],
        [{ text: "â¬… Ana MenÃ¼", callback_data: "/panel" }],
      ],
    });
    return;
  }

  if (cmd === "/arge") {
    const [hfVid, hfTts, vllmRel] = await Promise.all([
      fetch("https://huggingface.co/api/models?search=wan2&sort=downloads&direction=-1&limit=3")
        .then((r) => r.json())
        .catch(() => []),
      fetch("https://huggingface.co/api/models?search=turkish+tts&sort=downloads&direction=-1&limit=3")
        .then((r) => r.json())
        .catch(() => []),
      fetch("https://api.github.com/repos/vllm-project/vllm/releases/latest", {
        headers: { "User-Agent": "MertEngineBot" },
      })
        .then((r) => r.json())
        .catch(() => ({})),
    ]);
    const lines = ["ğŸ”¬ CANLI AR-GE RADARI (HuggingFace + GitHub)"];
    lines.push("");
    lines.push("ğŸ¬ Video Modelleri (Wan):");
    if (Array.isArray(hfVid) && hfVid.length) {
      for (const m of hfVid) lines.push(`â€¢ ${m.id} (${m.downloads || 0} ind.)`);
    } else {
      lines.push("â€¢ Veri alÄ±namadÄ±");
    }
    lines.push("");
    lines.push("ğŸ™ TÃ¼rkÃ§e TTS Modelleri:");
    if (Array.isArray(hfTts) && hfTts.length) {
      for (const m of hfTts) lines.push(`â€¢ ${m.id} (${m.downloads || 0} ind.)`);
    } else {
      lines.push("â€¢ Veri alÄ±namadÄ±");
    }
    lines.push("");
    lines.push(`âš¡ vLLM Son SÃ¼rÃ¼m: ${vllmRel?.tag_name || "â€”"}`);
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, lines.join("\n"), {
      inline_keyboard: [
        [
          { text: "ğŸ”„ Yenile", callback_data: "/arge" },
          { text: "â¬… Ana MenÃ¼", callback_data: "/panel" },
        ],
      ],
    });
    return;
  }

  if (cmd === "/kanal") {
    const token = await ytAccessToken(env);
    if (!token) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "YouTube baÄŸlantÄ±sÄ± eksik veya yenilenemedi.", SYSTEM_MENU);
      return;
    }
    const ch = await fetch(
      "https://www.googleapis.com/youtube/v3/channels?part=snippet,statistics&mine=true",
      { headers: { Authorization: `Bearer ${token}` } }
    ).then((r) => r.json());
    const item = ch?.items?.[0];
    if (!item) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "Kanal bilgisi alÄ±namadÄ±.", SYSTEM_MENU);
      return;
    }
    const st = item.statistics || {};
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      [
        `ğŸ“ˆ ${item.snippet?.title || "YouTube Kanal"}`,
        `ğŸ‘¥ Abone: ${st.subscriberCount || "0"}`,
        `ğŸ‘ Toplam Ä°zlenme: ${st.viewCount || "0"}`,
        `ğŸ¬ Video SayÄ±sÄ±: ${st.videoCount || "0"}`,
      ].join("\n"),
      YT_MENU
    );
    return;
  }

  if (cmd === "/sonvideolar") {
    const token = await ytAccessToken(env);
    if (!token) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "YouTube baÄŸlantÄ±sÄ± eksik.", SYSTEM_MENU);
      return;
    }
    const ch = await fetch(
      "https://www.googleapis.com/youtube/v3/channels?part=contentDetails&mine=true",
      { headers: { Authorization: `Bearer ${token}` } }
    ).then((r) => r.json());
    const uploadsId = ch?.items?.[0]?.contentDetails?.relatedPlaylists?.uploads;
    if (!uploadsId) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "YÃ¼kleme listesi bulunamadÄ±.", YT_MENU);
      return;
    }
    const pl = await fetch(
      `https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId=${uploadsId}&maxResults=5`,
      { headers: { Authorization: `Bearer ${token}` } }
    ).then((r) => r.json());
    const ids = (pl?.items || []).map((i) => i.snippet?.resourceId?.videoId).filter(Boolean);
    if (!ids.length) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "HenÃ¼z video yok.", YT_MENU);
      return;
    }
    const vids = await fetch(
      `https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics&id=${ids.join(",")}`,
      { headers: { Authorization: `Bearer ${token}` } }
    ).then((r) => r.json());
    const lines = ["ğŸ¬ SON 5 YOUTUBE VÄ°DEON:"];
    for (const v of vids?.items || []) {
      const s = v.statistics || {};
      lines.push(
        `\nâ€¢ ${v.snippet?.title || "Video"}\n  ğŸ‘ ${s.viewCount || 0} | ğŸ‘ ${s.likeCount || 0} | ğŸ’¬ ${s.commentCount || 0}\n  https://youtube.com/shorts/${v.id}`
      );
    }
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, lines.join("\n"), YT_MENU);
    return;
  }

  if (cmd === "/yorumlar") {
    const token = await ytAccessToken(env);
    if (!token) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "YouTube baÄŸlantÄ±sÄ± eksik.", SYSTEM_MENU);
      return;
    }
    const ch = await fetch(
      "https://www.googleapis.com/youtube/v3/channels?part=id&mine=true",
      { signal: AbortSignal.timeout(7000), headers: { Authorization: `Bearer ${token}` } }
    )
      .then((r) => r.json())
      .catch(() => ({}));
    const chId = ch?.items?.[0]?.id;
    if (!chId) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "Kanal ID alÄ±namadÄ±.", YT_MENU);
      return;
    }
    const cm = await fetch(
      `https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&allThreadsRelatedToChannelId=${chId}&maxResults=3&order=time`,
      { signal: AbortSignal.timeout(7000), headers: { Authorization: `Bearer ${token}` } }
    )
      .then((r) => r.json())
      .catch(() => ({}));
    const items = cm?.items || [];
    if (!items.length) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "ğŸ’¬ HenÃ¼z yeni yorum yok.", YT_MENU);
      return;
    }
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, `ğŸ’¬ Son ${items.length} yorum iÃ§in yanÄ±t taslaklarÄ± hazÄ±rlanÄ±yor...`, YT_MENU);
    for (const c of items) {
      const top = c.snippet?.topLevelComment || {};
      const sn = top.snippet || {};
      const commentId = top.id || "";
      const author = sn.authorDisplayName || "Ä°zleyici";
      const textOrig = String(sn.textOriginal || "").slice(0, 300);
      if (!commentId || !textOrig) continue;
      let draft = "";
      if (env.GROQ_API_KEY) {
        draft = await askGroq(
          env,
          `SessizKazanÃ§ YouTube kanalÄ±na gelen ÅŸu yoruma SADECE tek cÃ¼mlelik samimi, sÄ±cak, doÄŸal bir TÃ¼rkÃ§e yanÄ±t yaz (tÄ±rnak veya aÃ§Ä±klama ekleme):\n"${textOrig}"`,
          []
        );
      }
      if (!draft) draft = "Ã‡ok teÅŸekkÃ¼r ederim, gÃ¼zel yorumun beni mutlu etti!";
      const shortKey = String(Date.now()).slice(-7) + Math.random().toString(36).slice(2, 5);
      if (env.CHAT_MEMORY) {
        await env.CHAT_MEMORY.put(
          `yt_reply:${shortKey}`,
          JSON.stringify({ commentId, author, textOrig, draft }),
          { expirationTtl: 86400 }
        ).catch(() => {});
      }
      await tgRender(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        null,
        `ğŸ’¬ ${author}:\n"${textOrig}"\n\nâœï¸ Taslak YanÄ±t:\n"${draft}"`,
        {
          inline_keyboard: [
            [
              { text: "âœ… YouTube'a GÃ¶nder", callback_data: `/yorum_gonder ${shortKey}` },
              { text: "âŒ GeÃ§", callback_data: `/yorum_gec ${shortKey}` },
            ],
          ],
        }
      );
    }
    return;
  }

  if (cmd === "/yorum_gonder") {
    const shortKey = String(parts[1] || "").trim();
    if (!shortKey || !env.CHAT_MEMORY) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "YanÄ±t taslaÄŸÄ± bulunamadÄ±.", YT_MENU);
      return;
    }
    const saved = await env.CHAT_MEMORY.get(`yt_reply:${shortKey}`, { type: "json" }).catch(() => null);
    if (!saved?.commentId || !saved?.draft) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "YanÄ±t taslaÄŸÄ±nÄ±n sÃ¼resi dolmuÅŸ.", YT_MENU);
      return;
    }
    const token = await ytAccessToken(env);
    if (!token) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "YouTube baÄŸlantÄ±sÄ± yenilenemedi.", YT_MENU);
      return;
    }
    const pr = await fetch("https://www.googleapis.com/youtube/v3/comments?part=snippet", {
      method: "POST",
      signal: AbortSignal.timeout(8000),
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        snippet: {
          parentId: saved.commentId,
          textOriginal: saved.draft,
        },
      }),
    })
      .then((r) => r.json())
      .catch(() => ({}));
    await env.CHAT_MEMORY.delete(`yt_reply:${shortKey}`).catch(() => {});
    if (pr?.id) {
      await tgRender(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        messageId,
        `âœ… YanÄ±t YouTube'a gÃ¶nderildi!\n\nğŸ‘¤ ${saved.author}\nâœï¸ "${saved.draft}"`,
        YT_MENU
      );
    } else {
      await tgRender(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        messageId,
        `âŒ GÃ¶nderilemedi: ${pr?.error?.message || "bilinmeyen hata"}`,
        YT_MENU
      );
    }
    return;
  }

  if (cmd === "/yorum_gec") {
    const shortKey = String(parts[1] || "").trim();
    if (shortKey && env.CHAT_MEMORY) {
      await env.CHAT_MEMORY.delete(`yt_reply:${shortKey}`).catch(() => {});
    }
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "â­ Yorum geÃ§ildi.", YT_MENU);
    return;
  }

  if (cmd === "/ceviri") {
    const token = await ytAccessToken(env);
    if (!token) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "YouTube baÄŸlantÄ±sÄ± eksik.", YT_MENU);
      return;
    }
    let vidId = String(parts[1] || "").trim();
    if (!vidId) {
      // Video ID verilmediyse kendi kanalÄ±nÄ±n en son videosunu otomatik seÃ§
      const ch = await fetch(
        "https://www.googleapis.com/youtube/v3/channels?part=contentDetails&mine=true",
        { signal: AbortSignal.timeout(7000), headers: { Authorization: `Bearer ${token}` } }
      )
        .then((r) => r.json())
        .catch(() => ({}));
      const uploadsId = ch?.items?.[0]?.contentDetails?.relatedPlaylists?.uploads;
      if (uploadsId) {
        const pl = await fetch(
          `https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId=${uploadsId}&maxResults=1`,
          { signal: AbortSignal.timeout(7000), headers: { Authorization: `Bearer ${token}` } }
        )
          .then((r) => r.json())
          .catch(() => ({}));
        vidId = pl?.items?.[0]?.snippet?.resourceId?.videoId || "";
      }
    }
    if (!vidId) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "Video bulunamadÄ±. KullanÄ±m: /ceviri <videoId>", YT_MENU);
      return;
    }
    const vData = await fetch(
      `https://www.googleapis.com/youtube/v3/videos?part=snippet,localizations&id=${vidId}`,
      { signal: AbortSignal.timeout(7000), headers: { Authorization: `Bearer ${token}` } }
    )
      .then((r) => r.json())
      .catch(() => ({}));
    const vObj = vData?.items?.[0];
    if (!vObj?.snippet) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, `Video bilgisi alÄ±namadÄ± (${vidId}).`, YT_MENU);
      return;
    }
    const origTitle = String(vObj.snippet.title || "");
    const origDesc = String(vObj.snippet.description || "").slice(0, 1200);
    const langs = ["en", "de", "es", "fr", "ar", "pt", "ru", "ja"];

    const trRes = await fetch("https://api.groq.com/openai/v1/chat/completions", {
      method: "POST",
      signal: AbortSignal.timeout(20000),
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${env.GROQ_API_KEY}`,
      },
      body: JSON.stringify({
        model: "openai/gpt-oss-120b",
        messages: [
          {
            role: "system",
            content:
              "Sen profesyonel bir YouTube yerelleÅŸtirme uzmanÄ±sÄ±n. Verilen baÅŸlÄ±k ve aÃ§Ä±klamayÄ± tam olarak ÅŸu 8 dile doÄŸal ve merak uyandÄ±rÄ±cÄ± ÅŸekilde Ã§evir: en, de, es, fr, ar, pt, ru, ja. " +
              'SADECE geÃ§erli bir JSON dÃ¶ndÃ¼r: {"en":{"title":"...","description":"..."},"de":{...},...}. ' +
              "BaÅŸlÄ±klar en fazla 95 karakter olsun.",
          },
          {
            role: "user",
            content: `BaÅŸlÄ±k: ${origTitle}\n\nAÃ§Ä±klama: ${origDesc}`,
          },
        ],
        temperature: 0.2,
        max_tokens: 2400,
      }),
    })
      .then((r) => r.json())
      .catch(() => ({}));
    const raw = trRes?.choices?.[0]?.message?.content?.trim() || "";
    const jm = raw.match(/\{[\s\S]*\}/);
    if (!jm) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "âŒ Ã‡eviri JSON'Ä± Ã¼retilemedi, tekrar dener misin?", YT_MENU);
      return;
    }
    let parsed;
    try {
      parsed = JSON.parse(jm[0]);
    } catch {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "âŒ Ã‡eviri JSON'Ä± Ã§Ã¶zÃ¼mlenemedi.", YT_MENU);
      return;
    }
    const mergedLocs = { ...(vObj.localizations || {}) };
    const added = [];
    for (const code of langs) {
      const entry = parsed[code];
      if (entry?.title) {
        mergedLocs[code] = {
          title: String(entry.title).slice(0, 100),
          description: String(entry.description || "").slice(0, 4500),
        };
        added.push(code.toUpperCase());
      }
    }
    if (!added.length) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "âŒ GeÃ§erli Ã§eviri dili Ã§Ä±kmadÄ±.", YT_MENU);
      return;
    }
    const upRes = await fetch("https://www.googleapis.com/youtube/v3/videos?part=snippet,localizations", {
      method: "PUT",
      signal: AbortSignal.timeout(10000),
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        id: vidId,
        snippet: {
          title: origTitle,
          description: vObj.snippet.description || "",
          categoryId: vObj.snippet.categoryId || "22",
          defaultLanguage: vObj.snippet.defaultLanguage || "tr",
        },
        localizations: mergedLocs,
      }),
    })
      .then((r) => r.json())
      .catch(() => ({}));
    if (upRes?.id) {
      await tgRender(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        messageId,
        [
          `ğŸŒ 8 DÄ°LDE Ã‡EVÄ°RÄ° YAYINLANDI!`,
          `ğŸ¬ Video: ${origTitle}`,
          `ğŸ—£ Diller: ${added.join(", ")}`,
          `ğŸ”— https://youtu.be/${vidId}`,
        ].join("\n"),
        YT_MENU
      );
    } else {
      await tgRender(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        messageId,
        `âŒ YouTube gÃ¼ncelleme hatasÄ±: ${upRes?.error?.message || "bilinmeyen hata"}`,
        YT_MENU
      );
    }
    return;
  }

  if (cmd === "/yayin_mod") {
    const choice = String(parts[1] || "").toLowerCase();
    let mode = "manuel";
    if (env.CHAT_MEMORY) {
      if (choice === "auto" || choice === "otomatik") {
        await env.CHAT_MEMORY.put("yt_upload_mode", "auto").catch(() => {});
        mode = "auto";
      } else if (choice === "manuel" || choice === "manual") {
        await env.CHAT_MEMORY.put("yt_upload_mode", "manuel").catch(() => {});
        mode = "manuel";
      } else {
        mode = (await env.CHAT_MEMORY.get("yt_upload_mode").catch(() => null)) || "manuel";
      }
    }
    const isAuto = mode === "auto";
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      [
        "ğŸš€ YOUTUBE YAYIN MODU",
        `â€¢ Åu anki mod: ${isAuto ? "ğŸŸ¢ OTOMATÄ°K (render bitince kapak/baÅŸlÄ±k/aÃ§Ä±klama + YouTube yÃ¼kleme)" : "âšª MANUEL (senin onayÄ±nÄ± bekler)"}`,
        "",
        "Tek dokunuÅŸla deÄŸiÅŸtir:",
      ].join("\n"),
      {
        inline_keyboard: [
          [
            { text: isAuto ? "âœ… Otomatik (Aktif)" : "ğŸŸ¢ Otomatik Yap", callback_data: "/yayin_mod auto" },
            { text: !isAuto ? "âœ… Manuel (Aktif)" : "âšª Manuel Yap", callback_data: "/yayin_mod manuel" },
          ],
          [
            { text: "ğŸ¬ Video MenÃ¼sÃ¼", callback_data: "/kat_video" },
            { text: "ğŸ“º YouTube", callback_data: "/kat_yt" },
          ],
          [{ text: "â¬… Ana MenÃ¼", callback_data: "/panel" }],
        ],
      }
    );
    return;
  }

  if (cmd === "/otofabrika") {
    const choice = String(parts[1] || "").toLowerCase();
    let active = false;
    let podNote = "";
    if (env.CHAT_MEMORY) {
      if (choice === "ac" || choice === "on") {
        await env.CHAT_MEMORY.put("otofabrika_mode", "on").catch(() => {});
        active = true;
        // Otomatik A40 pod baÅŸlat / yoksa veya hatalÄ±ysa yeni A40 aÃ§ (esp5gmxb9r diskiyle)
        const rp = await runpodGql(
          env.RUNPOD_API_KEY,
          "{ myself { pods { id name desiredStatus } } }"
        );
        const pods = rp?.data?.myself?.pods || [];
        const running = pods.find((p) => p.desiredStatus === "RUNNING");
        if (running) {
          podNote = `â€¢ Pod: ğŸŸ¢ Zaten aÃ§Ä±k (${running.name} â€¢ ${running.id})`;
        } else {
          let resumed = null;
          if (pods.length) {
            const target = pods.find((p) => p.id === DEFAULT_POD_ID) || pods[0];
            const rr = await runpodGql(
              env.RUNPOD_API_KEY,
              "mutation($id: String!) { podResume(input: { podId: $id, gpuCount: 1 }) { id name desiredStatus } }",
              { id: target.id }
            );
            resumed = rr?.data?.podResume || null;
          }
          if (resumed?.id) {
            podNote = `â€¢ Pod: ğŸŸ¢ Otomatik baÅŸlatÄ±ldÄ± (${resumed.name || resumed.id})`;
          } else {
            const cr = await runpodGql(
              env.RUNPOD_API_KEY,
              `mutation($input: PodFindAndDeployOnDemandInput!) {
                podFindAndDeployOnDemand(input: $input) { id name desiredStatus }
              }`,
              {
                input: {
                  cloudType: "SECURE",
                  gpuCount: 1,
                  gpuTypeId: "NVIDIA A40",
                  volumeInGb: 0,
                  containerDiskInGb: 20,
                  networkVolumeId: "esp5gmxb9r",
                  name: "mert-engine-a40-auto",
                  imageName: "runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04",
                  ports: "8080/http,19123/http",
                },
              }
            );
            const created = cr?.data?.podFindAndDeployOnDemand;
            podNote = created?.id
              ? `â€¢ Pod: ğŸŸ¢ Yeni A40 pod aÃ§Ä±ldÄ± (${created.name} â€¢ ${created.id})`
              : `â€¢ Pod: â³ A40 stok bekleniyor (${cr?.errors?.[0]?.message || "uygun A40 yok"}) â€” Yeniden BaÅŸlat ile tekrar dene.`;
          }
        }
      } else if (choice === "kapat" || choice === "off") {
        await env.CHAT_MEMORY.put("otofabrika_mode", "off").catch(() => {});
        active = false;
      } else {
        active = (await env.CHAT_MEMORY.get("otofabrika_mode").catch(() => null)) === "on";
      }
    }
    const modeNote = active
      ? "ğŸŸ¢ Ã‡ALIÅIYOR (sÄ±rayla tek tek! Biri bitmeden diÄŸerine geÃ§mez, sÄ±fÄ±r Ã§akÄ±ÅŸma.)"
      : "âšª DURDURULDU (sen baÅŸlatana kadar otomatik yeni fikir Ã¼retmez.)";
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      [
        "ğŸ­ OTO-FABRÄ°KA MODU",
        `â€¢ Durum: ${modeNote}`,
        podNote,
        "â€¢ Kural: Her seferinde 1 video â€¢ Sadece NVIDIA A40 + esp5gmxb9r diski.",
        "",
        "Tek dokunuÅŸla yÃ¶net:",
      ]
        .filter(Boolean)
        .join("\n"),
      {
        inline_keyboard: [
          [
            { text: active ? "ğŸ”„ Yeniden BaÅŸlat (A40)" : "ğŸŸ¢ BaÅŸlat (A40 Oto)", callback_data: "/otofabrika ac" },
            { text: !active ? "âœ… Durdu" : "ğŸ›‘ Durdur", callback_data: "/otofabrika kapat" },
          ],
          [
            { text: "ğŸª„ Sihirbaz", callback_data: "/uret_sihirbaz" },
            { text: "ğŸ“‹ Kuyruk", callback_data: "/uret_liste" },
          ],
          [{ text: "â¬… Video MenÃ¼sÃ¼", callback_data: "/kat_video" }],
        ],
      }
    );
    return;
  }

  if (cmd === "/uret") {
    const konu = parts.slice(1).join(" ").trim();
    if (!konu) {
      await tgRender(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        messageId,
        "KullanÄ±m: /uret <konu>\nÃ–rnek: /uret PÄ±t fÄ±rtÄ±nada kayÄ±p yÄ±ldÄ±zÄ± bulur",
        MAIN_MENU
      );
      return;
    }
    let kuyruk = [];
    if (env.CHAT_MEMORY) {
      try {
        const saved = await env.CHAT_MEMORY.get("uret_kuyruk", { type: "json" });
        if (Array.isArray(saved)) kuyruk = saved;
      } catch {
        kuyruk = [];
      }
      kuyruk.push({
        id: String(Date.now()).slice(-6),
        konu,
        tarih: new Date().toISOString().slice(0, 16).replace("T", " "),
      });
      await env.CHAT_MEMORY.put("uret_kuyruk", JSON.stringify(kuyruk.slice(-30)));
    }
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      `ğŸ¬ Ãœretim kuyruÄŸuna eklendi (#${kuyruk.length}):\n"${konu}"\n\nPod aÃ§Ä±ldÄ±ÄŸÄ±nda otonom hattan Ã¼retilmeye hazÄ±r.`,
      {
        inline_keyboard: [
          [
            { text: "ğŸ“ Senaryo Ã‡Ä±kar", callback_data: `/senaryo ${konu.slice(0, 22)}` },
            { text: "ğŸ¥ Video Motoru", callback_data: "/video_durum" },
          ],
          [
            { text: "ğŸ“‹ KuyruÄŸu GÃ¶r", callback_data: "/uret_liste" },
            { text: "ğŸ–¥ Podlar", callback_data: "/podlar" },
          ],
        ],
      }
    );
    return;
  }

  if (cmd === "/uret_liste") {
    let kuyruk = [];
    if (env.CHAT_MEMORY) {
      try {
        const saved = await env.CHAT_MEMORY.get("uret_kuyruk", { type: "json" });
        if (Array.isArray(saved)) kuyruk = saved;
      } catch {
        kuyruk = [];
      }
    }
    const lines = ["ğŸ¬ ÃœRETÄ°M KUYRUÄU:"];
    if (!kuyruk.length) {
      lines.push("Kuyruk boÅŸ. Eklemek iÃ§in: /uret <konu> veya /uret_sihirbaz");
    } else {
      for (const k of kuyruk.slice(-10)) {
        lines.push(`â€¢ #${k.id} (${k.tarih}): ${k.konu}`);
      }
    }
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, lines.join("\n"), {
      inline_keyboard: [
        [
          { text: "ğŸª„ Sihirbazla Ekle", callback_data: "/uret_sihirbaz" },
          { text: "ğŸ—‘ KuyruÄŸu Temizle", callback_data: "/uret_temizle" },
        ],
        [
          { text: "ğŸ”„ Yenile", callback_data: "/uret_liste" },
          { text: "â¬… Video MenÃ¼sÃ¼", callback_data: "/kat_video" },
        ],
      ],
    });
    return;
  }

  if (cmd === "/uret_temizle") {
    if (env.CHAT_MEMORY) {
      await env.CHAT_MEMORY.delete("uret_kuyruk").catch(() => {});
    }
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      "ğŸ—‘ Ãœretim kuyruÄŸu tamamen temizlendi (0 Ã¶ÄŸe).",
      VIDEO_MENU
    );
    return;
  }

  if (cmd === "/uret_sihirbaz") {
    const forcePrep = String(parts[1] || "").toLowerCase() === "hazirla";
    let statusBanner = "â„¹ï¸ Sadece fikir/prompt hazÄ±rlama modu (GPU kapalÄ±, $0/saat).";
    if (!forcePrep) {
      const rp = await runpodGql(
        env.RUNPOD_API_KEY,
        "{ myself { pods { id name desiredStatus machine { gpuDisplayName } } } }"
      );
      const runningPods = (rp?.data?.myself?.pods || []).filter((p) => p.desiredStatus === "RUNNING");
      if (!runningPods.length) {
        await tgRender(
          env.TELEGRAM_BOT_TOKEN,
          chatId,
          messageId,
          "â³ SÄ°STEM HENÃœZ AÃ‡IK DEÄÄ°L!\nÅu an Ã§alÄ±ÅŸan RunPod podu yok ($0/saat).\n\nPodu aÃ§Ä±p aÃ§Ä±ldÄ±ÄŸÄ±nÄ± doÄŸruladÄ±ktan sonra Ã¼retime izin verilir:",
          {
            inline_keyboard: [
              [
                { text: "ğŸ–¥ Podlar â†’ AÃ§", callback_data: "/podlar" },
                { text: "ğŸ”„ Tekrar Kontrol Et", callback_data: "/uret_sihirbaz" },
              ],
              [{ text: "ğŸ“ Yine de Prompt/Fikir HazÄ±rla", callback_data: "/uret_sihirbaz hazirla" }],
              [{ text: "â¬… Video MenÃ¼sÃ¼", callback_data: "/kat_video" }],
            ],
          }
        );
        return;
      }
      const p = runningPods[0];
      statusBanner = `âœ… POD AÃ‡IK & HAZIR: ${p.name} (${p.machine?.gpuDisplayName || "GPU"})`;
    }
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      `${statusBanner}\n\nğŸª„ AI VÄ°DEO SÄ°HÄ°RBAZI (1/3)\nNe tarz bir video Ã¼retelim? Birini seÃ§:`,
      {
        inline_keyboard: [
          [
            { text: "ğŸ¬ Sinematik", callback_data: "/uret_tarz sinematik" },
            { text: "ğŸ§¸ Pixar 3D", callback_data: "/uret_tarz pixar" },
          ],
          [
            { text: "ğŸŒ Anime", callback_data: "/uret_tarz anime" },
            { text: "ğŸ”¥ Viral Shorts", callback_data: "/uret_tarz viral" },
          ],
          [
            { text: "ğŸ˜± Korku / Gizem", callback_data: "/uret_tarz korku" },
            { text: "ğŸ¤– Son Fener (PÄ±t)", callback_data: "/uret_tarz fener" },
          ],
          [{ text: "â¬… Video MenÃ¼sÃ¼", callback_data: "/kat_video" }],
        ],
      }
    );
    return;
  }

  if (cmd === "/uret_tarz") {
    const tarz = String(parts[1] || "sinematik").toLowerCase();
    const tarzLabels = {
      sinematik: "Sinematik",
      pixar: "Pixar 3D",
      anime: "Anime",
      viral: "Viral Shorts",
      korku: "Korku / Gizem",
      fener: "Son Fener (PÄ±t)",
    };
    const label = tarzLabels[tarz] || tarz;
    let ideas = [
      `KaranlÄ±k ormanda parlayan gizemli kapÄ± (${label})`,
      `ZamanÄ± durduran eski cep saati (${label})`,
      `BulutlarÄ±n Ã¼stÃ¼ndeki terk edilmiÅŸ ÅŸehir (${label})`,
    ];
    if (env.GROQ_API_KEY) {
      const worlds = [
        "uzay istasyonu", "okyanus dibi", "antik uygarlÄ±k", "sibernetik gece ÅŸehri",
        "buzul maÄŸarasÄ±", "kÄ±zÄ±l Ã§Ã¶l", "rÃ¼ya alemi", "terk edilmiÅŸ lunapark",
        "dev orman", "volkanik ada", "sisli tren garÄ±", "zaman tÃ¼neli",
        "yÃ¼zen ada", "yeraltÄ± laboratuvarÄ±", "eski saat kulesi", "neon pazar",
      ];
      const pickA = worlds[Math.floor(Math.random() * worlds.length)];
      const pickB = worlds[Math.floor(Math.random() * worlds.length)];
      const seed = `${Date.now().toString().slice(-6)}-${Math.floor(Math.random() * 999999)}`;
      for (const model of ["openai/gpt-oss-120b", "qwen/qwen3.8-27b"]) {
        try {
          const gr = await fetch("https://api.groq.com/openai/v1/chat/completions", {
            method: "POST",
            signal: AbortSignal.timeout(15000),
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${env.GROQ_API_KEY}`,
            },
            body: JSON.stringify({
              model,
              messages: [
                {
                  role: "system",
                  content: "Sen aÅŸÄ±rÄ± yaratÄ±cÄ± bir YouTube Shorts fikir Ã¼reticisisin. Her seferinde daha Ã¶nce hiÃ§ Ã¼retilmemiÅŸ, bambaÅŸka, Ã§arpÄ±cÄ± fikirler ver. SADECE JSON dizi dÃ¶ndÃ¼r.",
                },
                {
                  role: "user",
                  content: `"${label}" tarzÄ±nda YouTube Shorts iÃ§in BÄ°RBÄ°RÄ°NDEN TAMAMEN FARKLI 3 yeni tek cÃ¼mlelik TÃ¼rkÃ§e video fikri Ã¼ret. (Tohum: ${seed}, ortam ilhamÄ±: ${pickA}, ${pickB}). SADECE JSON dizi dÃ¶ndÃ¼r: ["fikir 1","fikir 2","fikir 3"]`,
                },
              ],
              temperature: 1.0,
              max_tokens: 1200,
            }),
          });
          const gd = await gr.json().catch(() => ({}));
          const rawTxt = gd?.choices?.[0]?.message?.content?.trim() || "";
          const m = rawTxt.match(/\[[\s\S]*\]/);
          if (m) {
            const parsed = JSON.parse(m[0]);
            if (Array.isArray(parsed) && parsed.length >= 2) {
              ideas = parsed.slice(0, 3).map((x) => String(x).slice(0, 140));
              break;
            }
          }
        } catch {
          // sonraki modele geÃ§
        }
      }
    }
    const baseKey = String(Date.now()).slice(-7);
    const rows = [];
    const lines = [`ğŸª„ AI VÄ°DEO SÄ°HÄ°RBAZI (2/3) â€” ${label}`, "Bir fikir seÃ§, prompt + kuyruk otomatik oluÅŸsun:", ""];
    for (let i = 0; i < ideas.length; i++) {
      const k = `${baseKey}_${i}`;
      if (env.CHAT_MEMORY) {
        await env.CHAT_MEMORY.put(
          `wiz:${k}`,
          JSON.stringify({ tarz: label, fikir: ideas[i] }),
          { expirationTtl: 3600 }
        ).catch(() => {});
      }
      lines.push(`${i + 1}) ${ideas[i]}`);
      rows.push([{ text: `${i + 1}) ${ideas[i].slice(0, 36)}`, callback_data: `/uret_sec ${k}` }]);
    }
    rows.push([
      { text: "ğŸ”„ Yeni Fikirler", callback_data: `/uret_tarz ${tarz} ${Math.floor(Math.random() * 99999)}` },
      { text: "â¬… Tarz SeÃ§", callback_data: "/uret_sihirbaz" },
    ]);
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, lines.join("\n"), { inline_keyboard: rows });
    return;
  }

  if (cmd === "/uret_sec") {
    const k = String(parts[1] || "").trim();
    const item = env.CHAT_MEMORY ? await env.CHAT_MEMORY.get(`wiz:${k}`, { type: "json" }).catch(() => null) : null;
    if (!item?.fikir) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "Fikrin sÃ¼resi dolmuÅŸ, yeniden seÃ§:", VIDEO_MENU);
      return;
    }
    const fullTopic = `[${item.tarz}] ${item.fikir}`;
    let pkg = "";
    if (env.GROQ_API_KEY) {
      const dirSys =
        "Sen dÃ¼nya Ã§apÄ±nda bir YouTube Shorts yÃ¶netmeni ve Wan 2.1 prompt mÃ¼hendisisin. " +
        "KÄ±sa veya yÃ¼zeysel yazma; her sahne iÃ§in kamera aÃ§Ä±sÄ±, lens, hareket, Ä±ÅŸÄ±k, renk paleti ve atmosfer iÃ§eren " +
        "UZUN, SÄ°NEMATÄ°K ve BÄ°REBÄ°R KOPYALA-YAPIÅTIR Ã¼retime hazÄ±r Ä°ngilizce Wan 2.1 promptlarÄ± yaz.";
      const dirUser =
        `Åu Shorts videosu iÃ§in eksiksiz Ã¼retim paketi yaz: "${fullTopic}"\n\n` +
        `Zorunlu format:\n` +
        `1) BAÅLIK (merak uyandÄ±ran + #Shorts)\n` +
        `2) AÃ‡IKLAMA + 5 Hashtag\n` +
        `3) 4 SAHNE (Sahne 1..4):\n` +
        `   - TÃ¼rkÃ§e Seslendirme (1 vurucu cÃ¼mle)\n` +
        `   - Ä°ngilizce Wan 2.1 Prompt (kamera, hareket, Ä±ÅŸÄ±k, doku, atmosfer dahil 35-55 kelimelik detaylÄ± sinematik paragraf; 9:16 vertical format)`;
      for (const model of ["openai/gpt-oss-120b", "qwen/qwen3.8-27b"]) {
        try {
          const r = await fetch("https://api.groq.com/openai/v1/chat/completions", {
            method: "POST",
            signal: AbortSignal.timeout(20000),
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${env.GROQ_API_KEY}`,
            },
            body: JSON.stringify({
              model,
              messages: [
                { role: "system", content: dirSys },
                { role: "user", content: dirUser },
              ],
              temperature: 0.65,
              max_tokens: 1600,
            }),
          });
          const d = await r.json().catch(() => ({}));
          const txt = d?.choices?.[0]?.message?.content?.trim() || "";
          if (txt.length > 80) {
            pkg = txt;
            break;
          }
        } catch {
          // sonraki modele geÃ§
        }
      }
    }
    let kuyruk = [];
    if (env.CHAT_MEMORY) {
      try {
        const saved = await env.CHAT_MEMORY.get("uret_kuyruk", { type: "json" });
        if (Array.isArray(saved)) kuyruk = saved;
      } catch {
        kuyruk = [];
      }
      kuyruk.push({
        id: String(Date.now()).slice(-6),
        konu: fullTopic,
        tarih: new Date().toISOString().slice(0, 16).replace("T", " "),
      });
      await env.CHAT_MEMORY.put("uret_kuyruk", JSON.stringify(kuyruk.slice(-30))).catch(() => {});
      await env.CHAT_MEMORY.delete(`wiz:${k}`).catch(() => {});
    }
    await tgRender(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      messageId,
      `âœ… KUYRUÄA EKLENDÄ° (#${kuyruk.length})\nğŸ¬ ${fullTopic}\n\n${pkg || "Prompt hazÄ±r."}`.slice(0, 3900),
      {
        inline_keyboard: [
          [
            { text: "ğŸ¥ Video Motoru", callback_data: "/video_durum" },
            { text: "ğŸ–¥ Podlar", callback_data: "/podlar" },
          ],
          [
            { text: "ğŸª„ Yeni Sihirbaz", callback_data: "/uret_sihirbaz" },
            { text: "ğŸ“‹ Kuyruk", callback_data: "/uret_liste" },
          ],
        ],
      }
    );
    return;
  }

  if (cmd === "/ara") {
    const q = parts.slice(1).join(" ").trim();
    if (!q) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "KullanÄ±m: /ara <soru>\nÃ–rnek: /ara dolar kuru");
      return;
    }
    const hits = await webSearch(q);
    if (!hits) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "CanlÄ± aramada sonuÃ§ bulunamadÄ±, birazdan tekrar dener misin?");
      return;
    }
    const ans = await askGroq(
      env,
      `Soru: "${q}"\n\nCanlÄ± internet arama sonuÃ§larÄ±:\n${hits}\n\nBu sonuÃ§lara gÃ¶re kÄ±sa, net ve doÄŸru TÃ¼rkÃ§e cevap ver.`,
      []
    );
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, ans || hits);
    return;
  }

  if (cmd === "/senaryo") {
    const konu = parts.slice(1).join(" ").trim();
    if (!konu) {
      await tgRender(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        messageId,
        "KullanÄ±m: /senaryo <konu>\nÃ–rnek: /senaryo KÃ¼Ã§Ã¼k robot PÄ±t fÄ±rtÄ±nada kayÄ±p yÄ±ldÄ±zÄ± bulur",
        MAIN_MENU
      );
      return;
    }
    const prompt =
      `Åu konu iÃ§in 60 saniyelik YouTube Shorts paketi hazÄ±rla: "${konu}"\n\n` +
      `Format (kÄ±sa ve net TÃ¼rkÃ§e):\n` +
      `1) BAÅLIK (merak uyandÄ±ran + #Shorts)\n` +
      `2) AÃ‡IKLAMA + 5 HASHTAG\n` +
      `3) 4 SAHNE (her sahnede 1 kÄ±sa TÃ¼rkÃ§e anlatÄ±cÄ± cÃ¼mlesi + 1 Ä°ngilizce Wan 2.1 gÃ¶rsel promptu)`;
    const sonuc = await askGemini(env, prompt);
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, sonuc, MAIN_MENU);
    return;
  }

  if (cmd === "/evrim") {
    const istek = parts.slice(1).join(" ").trim();
    if (!istek) {
      await tgRender(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        messageId,
        "ğŸ§¬ KullanÄ±m: /evrim <istek>\nÃ–rnek: /evrim ping komutuna TÃ¼rkiye saatini ekle",
        MAIN_MENU
      );
      return;
    }
    const res = await runSelfEvolution(env, istek);
    if (res.ok) {
      await tgRender(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        messageId,
        [
          res.merged
            ? `âœ… OTONOM EVRÄ°M TAMAMLANDI (#${res.prNumber} MERGE EDÄ°LDÄ°!)`
            : `ğŸ§¬ EVRÄ°M PR AÃ‡ILDI (#${res.prNumber})`,
          `ğŸ“ Ã–zet: ${res.summary}`,
          `ğŸŒ¿ Branch: ${res.branch}`,
          res.mergeSha ? `ğŸ”— Merge SHA: ${String(res.mergeSha).slice(0, 7)}` : "",
          `ğŸ”— ${res.prUrl}`,
          res.merged ? "" : "\nOnaylarsan canlÄ± feat/evrim-motoru dalÄ±na merge edilir:",
        ]
          .filter(Boolean)
          .join("\n"),
        res.merged
          ? MAIN_MENU
          : {
              inline_keyboard: [
                [
                  { text: `âœ… PR #${res.prNumber} Merge Et`, callback_data: `/evrim_merge ${res.prNumber}` },
                  { text: "â¬… Ana MenÃ¼", callback_data: "/panel" },
                ],
              ],
            }
      );
    } else {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, `âŒ Evrim baÅŸarÄ±sÄ±z: ${res.error}`, MAIN_MENU);
    }
    return;
  }

  if (cmd === "/evrim_merge") {
    const prNum = String(parts[1] || "").trim();
    if (!prNum || !env.GITHUB_TOKEN) {
      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "PR numarasÄ± veya GITHUB_TOKEN eksik.", MAIN_MENU);
      return;
    }
    const mr = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/pulls/${prNum}/merge`, {
      method: "PUT",
      signal: AbortSignal.timeout(8000),
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: "application/vnd.github+json",
        "User-Agent": "MertEngineBot",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ merge_method: "squash" }),
    })
      .then((r) => r.json())
      .catch(() => ({}));
    const note = mr.merged
      ? `âœ… PR #${prNum} baÅŸarÄ±yla merge edildi! (${String(mr.sha || "").slice(0, 7)})`
      : `âŒ PR #${prNum} merge edilemedi: ${mr.message || "bilinmeyen hata"}`;
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, note, MAIN_MENU);
    return;
  }

  if (cmd === "/repo") {
    const res = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/commits?per_page=3`, {
      headers: { "User-Agent": "MertEngineBot" },
    });
    const commits = await res.json();
    const lines = [`ğŸ“¦ ${GITHUB_REPO}:`];
    if (Array.isArray(commits) && commits.length > 0) {
      for (const c of commits) {
        lines.push(`â€¢ ${String(c.sha || "").slice(0, 7)}: ${String(c.commit?.message || "").split("\n")[0]}`);
      }
    } else {
      lines.push(`https://github.com/${GITHUB_REPO}`);
    }
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, lines.join("\n"), SYSTEM_MENU);
    return;
  }

  const natural = cmd.startsWith("/") ? null : detectNaturalIntent(cmdText);
  if (natural) {
    await runCommand(natural, env, chatId, messageId);
    return;
  }

  if (cmd === "/unut") {
    if (env.CHAT_MEMORY) {
      await env.CHAT_MEMORY.delete(`chat:${chatId}`).catch(() => {});
    }
    await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, "ğŸ§¹ Sohbet hafÄ±zasÄ± temizlendi.", MAIN_MENU);
    return;
  }

  let queryText = cmdText;
  let routeHits = "";
  const norm = cmdText
    .toLowerCase()
    .replace(/Ä±/g, "i")
    .replace(/ÄŸ/g, "g")
    .replace(/Ã¼/g, "u")
    .replace(/ÅŸ/g, "s")
    .replace(/Ã¶/g, "o")
    .replace(/Ã§/g, "c");

  // 1) Ã–nce hafÄ±zayÄ± al
  let memHistory = [];
  if (env.CHAT_MEMORY) {
    try {
      const saved = await env.CHAT_MEMORY.get(`chat:${chatId}`, { type: "json" });
      if (Array.isArray(saved)) memHistory = saved.slice(-4);
    } catch {
      memHistory = [];
    }
  }

  // 2) AkÄ±llÄ± LLM YÃ¶nlendirici (HER ZAMAN Ä°LK): Bozuk/devrik/argo/kÄ±saltmalÄ± ne yazÄ±lÄ±rsa yazÄ±lsÄ±n anla!
  if (cmdText.split(/\s+/).length >= 2 && env.GROQ_API_KEY) {
    const route = await smartRoute(env, cmdText, memHistory);
    if (route && route.action && route.action !== "none") {
      const directCmds = {
        podlar: "/podlar",
        bakiye: "/bakiye",
        depolama: "/depolama",
        gpulist: "/gpulist",
        ozet: "/ozet",
        arge: "/arge",
        repo: "/repo",
        kanal: "/kanal",
        sonvideolar: "/sonvideolar",
        yorumlar: "/yorumlar",
        ac: "/ac",
        kapat: "/kapat",
        hepsinikapat: "/hepsinikapat",
        yeni_pod: "/yeni_pod",
        sil_liste: "/sil_liste",
        uret_liste: "/uret_liste",
        link: "/link",
        ping: "/ping",
        panel: "/panel",
        unut: "/unut",
      };
      if (directCmds[route.action]) {
        await runCommand(directCmds[route.action], env, chatId, messageId);
        return;
      }
      if (route.action === "uret" && route.query) {
        await runCommand(`/uret ${route.query}`, env, chatId, messageId);
        return;
      }
      if (route.action === "senaryo" && route.query) {
        await runCommand(`/senaryo ${route.query}`, env, chatId, messageId);
        return;
      }
      if (route.action === "evrim" && route.query) {
        await runCommand(`/evrim ${route.query}`, env, chatId, messageId);
        return;
      }
      if (route.action === "yt_search") {
        routeHits = await ytSearch(env, route.query || cmdText);
      } else if (route.action === "web_search") {
        routeHits = await webSearch(route.query || cmdText);
      }
    }
  }

  // 3) EÄŸer yÃ¶nlendirici veri dÃ¶ndÃ¼rmediyse ve "bu video / sadece kaÃ§ izlendi" gibi takip sorusuysa hafÄ±zadaki son video ID'sini Ã§ek
  const isFollowUp =
    /\b(bu|su|o)\s*(video|videonun|videosunun|kac|izlen|begeni|yorum)?\b/.test(norm) ||
    /\b(sadece\s*kac|izlenmesini|izlendini|izlenmis|begenisi|yorumu)\b/.test(norm);
  if (!routeHits && isFollowUp && memHistory.length) {
    try {
      const joined = memHistory.map((m) => m.parts?.[0]?.text || "").join("\n");
      const vidMatches = [...joined.matchAll(/(?:youtu\.be\/|shorts\/|v=)([a-zA-Z0-9_-]{11})/g)];
      const lastVid = vidMatches.length ? vidMatches[vidMatches.length - 1][1] : "";
      if (lastVid) {
        const token = await ytAccessToken(env);
        if (token) {
          const sMap = await ytVideoStatsMap(token, [lastVid]);
          const st = sMap[lastVid];
          if (st) {
            routeHits = `Son konuÅŸulan video canlÄ± istatistikleri:\n- ${st.title} (${st.channel}, ${st.date})\n  ğŸ‘ ${st.views} izlenme | ğŸ‘ ${st.likes} beÄŸeni | ğŸ’¬ ${st.comments} yorum | https://youtu.be/${lastVid}`;
          }
        }
      }
    } catch {
      // sonraki adÄ±ma geÃ§
    }
  }

  // 3) Yedek regex arama tetikleyicisi
  if (
    !routeHits &&
    (/\?/.test(cmdText) ||
      /\b(video|videosu|youtube|kanal|shorts|izlen|izlendi|izlenmis|begeni|begenisi|yorum|yorumu|abone|kim|nedir|nasil|nerede|neden|kac|fiyat|kur|dolar|euro|altin|hava|haber|mac|skor|guncel|son|yeni)\b/.test(
        norm
      ))
  ) {
    if (/\b(video|videosu|youtube|kanal|shorts|izlen|izlendi|izlenmis|begeni|begenisi|yorum|yorumu|abone)\b/.test(norm)) {
      routeHits = await ytSearch(env, cmdText);
    }
    if (!routeHits) {
      routeHits = await webSearch(cmdText);
    }
  }

  if (routeHits) {
    queryText = `${cmdText}\n\n[CanlÄ± internet/YouTube arama sonuÃ§larÄ±:\n${routeHits}\n]\nYukarÄ±daki canlÄ± sonuÃ§lara dayanarak doÄŸrudan, net ve uydurmadan TÃ¼rkÃ§e cevap ver.`;
  }
  const aiReply = await askGemini(env, queryText, chatId, true, cmdText);
  await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, aiReply);
}

async function smartRoute(env, userText, history = []) {
  try {
    const ctx = history
      .map((m) => `${m.role === "user" ? "Mert" : "Bot"}: ${String(m.parts?.[0]?.text || "").slice(0, 180)}`)
      .join("\n");
    const sys =
      "Sen bir JSON intent yÃ¶nlendiricisisin. SADECE tek bir JSON objesi dÃ¶ndÃ¼r, baÅŸka hiÃ§bir yazÄ± yazma.\n" +
      'Format: {"action":"...","query":"..."}\n' +
      "GeÃ§erli action deÄŸerleri:\n" +
      "- none: normal sohbet, selamlaÅŸma, fikir alÄ±ÅŸveriÅŸi\n" +
      "- podlar: pod/sunucu durumunu gÃ¶rmek\n" +
      "- ac / kapat / hepsinikapat / yeni_pod / sil_liste: RunPod iÅŸlemleri\n" +
      "- bakiye / depolama / gpulist / ozet / arge / repo / link / ping / panel / unut\n" +
      "- kanal / sonvideolar / yorumlar: Mert'in kendi YouTube kanalÄ±\n" +
      "- yt_search: herhangi bir YouTube kanalÄ± veya video aramasÄ±/istatistiÄŸi. Ã–NEMLÄ°: query alanÄ±na SADECE kanal veya video adÄ±nÄ± yaz (Ã¶rn: 'reymantis', 'enes batur', 'sessizkazanÃ§'). KullanÄ±cÄ± kanal adÄ± vermeden 'beÄŸeni yorumlarÄ± nasÄ±l' gibi takip sorusu sorarsa Ã¶nceki sohbetten kanal/video adÄ±nÄ± alÄ±p query'ye yaz!\n" +
      "- web_search: gÃ¼ncel internet aramasÄ± (hava, dolar, haber, skor, fiyat) (query=arama kelimesi)\n" +
      "- uret: Ã¼retim kuyruÄŸuna video eklemek veya video/bÃ¶lÃ¼m Ã¼retmek (Ã¶r: 'video Ã¼ret konusu ÅŸu, aÃ§Ä±klama bÃ¶yle olsun') (query=konu ve aÃ§Ä±klama)\n" +
      "- senaryo: Shorts senaryosu yazmak (query=konu)\n" +
      "- evrim: bota yeni Ã¶zellik/kod eklemek veya kendini geliÅŸtirmek iÃ§in GitHub PR aÃ§mak (query=istenen Ã¶zellik)\n" +
      "- uret_liste: Ã¼retim kuyruÄŸunu gÃ¶rmek" +
      (ctx ? `\n\nSon sohbet:\n${ctx}` : "");
    const res = await fetch("https://api.groq.com/openai/v1/chat/completions", {
      method: "POST",
      signal: AbortSignal.timeout(6000),
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${env.GROQ_API_KEY}`,
      },
      body: JSON.stringify({
        model: "qwen/qwen3.8-27b",
        messages: [
          { role: "system", content: sys },
          { role: "user", content: userText },
        ],
        temperature: 0,
        max_tokens: 120,
      }),
    });
    const data = await res.json().catch(() => ({}));
    const raw = data?.choices?.[0]?.message?.content?.trim() || "";
    const m = raw.match(/\{[\s\S]*\}/);
    if (!m) return null;
    return JSON.parse(m[0]);
  } catch {
    return null;
  }
}

function ghDecodeB64(b64) {
  const bin = atob(String(b64 || "").replace(/\s/g, ""));
  const bytes = Uint8Array.from(bin, (c) => c.charCodeAt(0));
  return new TextDecoder().decode(bytes);
}

function ghEncodeB64(text) {
  const bytes = new TextEncoder().encode(String(text));
  let bin = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    bin += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(bin);
}

async function runSelfEvolution(env, requestText) {
  if (!env.GITHUB_TOKEN) return { ok: false, error: "GITHUB_TOKEN secret eksik." };
  if (!env.GROQ_API_KEY) return { ok: false, error: "GROQ_API_KEY secret eksik." };

  const baseBranch = "feat/evrim-motoru";
  const filePath = "video/telegram/cloudflare_worker.js";
  const ghHeaders = {
    Authorization: `Bearer ${env.GITHUB_TOKEN}`,
    Accept: "application/vnd.github+json",
    "User-Agent": "MertEngineBot",
    "Content-Type": "application/json",
  };

  try {
    // 1) Base branch HEAD SHA + gÃ¼ncel dosya iÃ§eriÄŸini oku
    const [refRes, fileRes] = await Promise.all([
      fetch(`https://api.github.com/repos/${GITHUB_REPO}/git/ref/heads/${baseBranch}`, {
        signal: AbortSignal.timeout(8000),
        headers: ghHeaders,
      }).then((r) => r.json()),
      fetch(`https://api.github.com/repos/${GITHUB_REPO}/contents/${filePath}?ref=${baseBranch}`, {
        signal: AbortSignal.timeout(8000),
        headers: ghHeaders,
      }).then((r) => r.json()),
    ]);
    const baseSha = refRes?.object?.sha;
    const fileSha = fileRes?.sha;
    if (!baseSha || !fileSha || !fileRes?.content) {
      return { ok: false, error: "GitHub kaynak dosyasÄ± veya branch okunamadÄ±." };
    }
    const content = ghDecodeB64(fileRes.content);

    // 2) Groq 120B ile cerrahi JSON yama Ã¼ret â€” istekle en ilgili kod penceresini seÃ§!
    const kw = requestText
      .toLowerCase()
      .replace(/[^a-z0-9_ÄŸÃ¼ÅŸÄ±Ã¶Ã§\s]/g, " ")
      .split(/\s+/)
      .filter((w) => w.length >= 3);
    let winStart = 0;
    for (const word of kw) {
      const idx = content.toLowerCase().indexOf(word);
      if (idx > 6000) {
        winStart = Math.max(0, idx - 4000);
        break;
      }
    }
    const snippet = content.slice(winStart, winStart + 16000);
    const patchRes = await fetch("https://api.groq.com/openai/v1/chat/completions", {
      method: "POST",
      signal: AbortSignal.timeout(20000),
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${env.GROQ_API_KEY}`,
      },
      body: JSON.stringify({
        model: "openai/gpt-oss-120b",
        messages: [
          {
            role: "system",
            content:
              "Sen kÄ±demli bir Cloudflare Worker mÃ¼hendisisin. KullanÄ±cÄ±nÄ±n isteÄŸine gÃ¶re verilen JavaScript kodunda TEK bir cerrahi find/replace yamasÄ± Ã¼ret. " +
              'SADECE geÃ§erli tek bir JSON objesi dÃ¶ndÃ¼r: {"summary":"kÄ±sa TÃ¼rkÃ§e Ã¶zet","find":"dosyada BÄ°REBÄ°R geÃ§en benzersiz kod bloÄŸu","replace":"yeni kod bloÄŸu"}',
          },
          {
            role: "user",
            content: `Ä°stek: "${requestText}"\n\nKod (ilk bÃ¶lÃ¼m):\n\`\`\`js\n${snippet}\n\`\`\``,
          },
        ],
        temperature: 0.1,
        max_tokens: 900,
      }),
    }).then((r) => r.json());

    const raw = patchRes?.choices?.[0]?.message?.content?.trim() || "";
    const jm = raw.match(/\{[\s\S]*\}/);
    if (!jm) return { ok: false, error: "AI geÃ§erli yama JSON'Ä± Ã¼retemedi." };
    const patch = JSON.parse(jm[0]);
    if (!patch.find || typeof patch.replace !== "string" || !content.includes(patch.find)) {
      return { ok: false, error: "Ãœretilen yama dosyada birebir eÅŸleÅŸmedi." };
    }

    const updated = content.replace(patch.find, patch.replace);
    const newBranch = `evrim/${Date.now().toString().slice(-8)}`;

    // 3) Yeni branch oluÅŸtur
    const brRes = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/git/refs`, {
      method: "POST",
      signal: AbortSignal.timeout(8000),
      headers: ghHeaders,
      body: JSON.stringify({ ref: `refs/heads/${newBranch}`, sha: baseSha }),
    }).then((r) => r.json());
    if (!brRes?.ref) {
      return { ok: false, error: `Branch aÃ§Ä±lamadÄ±: ${brRes?.message || "bilinmeyen"}` };
    }

    // 4) DosyayÄ± yeni branch'e commit et
    const cmRes = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/contents/${filePath}`, {
      method: "PUT",
      signal: AbortSignal.timeout(10000),
      headers: ghHeaders,
      body: JSON.stringify({
        message: `feat(evrim): ${patch.summary || requestText.slice(0, 60)}`,
        content: ghEncodeB64(updated),
        sha: fileSha,
        branch: newBranch,
      }),
    }).then((r) => r.json());
    if (!cmRes?.commit?.sha) {
      return { ok: false, error: `Commit baÅŸarÄ±sÄ±z: ${cmRes?.message || "bilinmeyen"}` };
    }

    // 5) Pull Request aÃ§
    const prRes = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/pulls`, {
      method: "POST",
      signal: AbortSignal.timeout(10000),
      headers: ghHeaders,
      body: JSON.stringify({
        title: `ğŸ§¬ Evrim: ${patch.summary || requestText.slice(0, 60)}`,
        head: newBranch,
        base: baseBranch,
        body: `Telegram \`/evrim\` komutuyla otonom Ã¼retildi.\n\n**Ä°stek:** ${requestText}\n**Ã–zet:** ${patch.summary || "-"}`,
      }),
    }).then((r) => r.json());
    if (!prRes?.number) {
      return { ok: false, error: `PR aÃ§Ä±lamadÄ±: ${prRes?.message || "bilinmeyen"}` };
    }

    // 6) Otomatik squash merge (beklemeden feat/evrim-motoru dalÄ±na uygula)
    let merged = false;
    let mergeSha = "";
    try {
      const mRes = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/pulls/${prRes.number}/merge`, {
        method: "PUT",
        signal: AbortSignal.timeout(10000),
        headers: ghHeaders,
        body: JSON.stringify({ merge_method: "squash" }),
      }).then((r) => r.json());
      if (mRes?.merged) {
        merged = true;
        mergeSha = mRes.sha || "";
      }
    } catch {
      // merge baÅŸarÄ±sÄ±zsa Telegram'da manuel onay butonu gÃ¶sterilir
    }

    return {
      ok: true,
      prNumber: prRes.number,
      prUrl: prRes.html_url,
      branch: newBranch,
      summary: patch.summary || requestText,
      merged,
      mergeSha,
    };
  } catch (e) {
    return { ok: false, error: String(e?.message || e) };
  }
}

function istanbulNow() {
  return new Date().toLocaleString("tr-TR", {
    timeZone: "Europe/Istanbul",
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function fmtNum(n) {
  const num = Number(n || 0);
  return Number.isFinite(num) ? num.toLocaleString("tr-TR") : "0";
}

async function ytVideoStatsMap(token, ids) {
  const map = {};
  const cleanIds = ids.filter(Boolean).slice(0, 10);
  if (!cleanIds.length) return map;
  try {
    const res = await fetch(
      `https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics&id=${cleanIds.join(",")}`,
      { signal: AbortSignal.timeout(7000), headers: { Authorization: `Bearer ${token}` } }
    );
    const data = await res.json().catch(() => ({}));
    for (const v of data?.items || []) {
      const s = v.statistics || {};
      map[v.id] = {
        views: fmtNum(s.viewCount),
        likes: fmtNum(s.likeCount),
        comments: fmtNum(s.commentCount),
        title: v.snippet?.title || "",
        date: String(v.snippet?.publishedAt || "").slice(0, 10),
        channel: v.snippet?.channelTitle || "",
      };
    }
  } catch {
    // sessizce geÃ§
  }
  return map;
}

async function ytSearch(env, query) {
  try {
    const token = await ytAccessToken(env);
    if (!token) return "";
    const cleanQ = query
      .replace(/[?!.,;:()"]/g, " ")
      .replace(/\b(en son|een son|son|videosu|videosunun|video|videolar|videolari|verileri|veri|istatistik|istatistikleri|durumu|durum|nasil|nasÄ±l|diyorum|kac|kaÃ§|izlendi|izlenmis|izlenmiÅŸ|izlenme|begeni|beÄŸeni|begenisi|beÄŸenisi|begenileri|beÄŸenileri|like|yorum|yorumu|yorumlar|yorumlari|yorumlarÄ±|abone|ne|nedir|dedim|youtube|yeni|kanal|kanali|mi|bu|su|o|analiz|goster|bak|sadece|sÃ¶yle|soyle|versene|bana|bi|simdi|ÅŸimdi|butun|bÃ¼tÃ¼n|hepsi)\b/gi, " ")
      .replace(/\s+/g, " ")
      .trim();
    if (!cleanQ) return "";

    // 1) En iyi 5 kanal adayÄ±nÄ± bul, resmi/gerÃ§ek kanalÄ± (isim eÅŸleÅŸmesi + en yÃ¼ksek abone) seÃ§
    const chSearch = await fetch(
      `https://www.googleapis.com/youtube/v3/search?part=snippet&type=channel&maxResults=5&q=${encodeURIComponent(cleanQ)}`,
      { signal: AbortSignal.timeout(7000), headers: { Authorization: `Bearer ${token}` } }
    ).then((r) => r.json()).catch(() => ({}));
    const candIds = (chSearch?.items || []).map((i) => i.id?.channelId).filter(Boolean);
    if (candIds.length) {
      const chInfo = await fetch(
        `https://www.googleapis.com/youtube/v3/channels?part=snippet,contentDetails,statistics&id=${candIds.join(",")}`,
        { signal: AbortSignal.timeout(7000), headers: { Authorization: `Bearer ${token}` } }
      ).then((r) => r.json()).catch(() => ({}));
      const normQ = cleanQ.toLowerCase().replace(/\s+/g, "");
      const chList = (chInfo?.items || []).slice().sort((a, b) => {
        const aTitle = String(a.snippet?.title || "").toLowerCase().replace(/\s+/g, "");
        const bTitle = String(b.snippet?.title || "").toLowerCase().replace(/\s+/g, "");
        const aExact = aTitle === normQ ? 1 : aTitle.includes(normQ) ? 0.5 : 0;
        const bExact = bTitle === normQ ? 1 : bTitle.includes(normQ) ? 0.5 : 0;
        if (aExact !== bExact) return bExact - aExact;
        return Number(b.statistics?.subscriberCount || 0) - Number(a.statistics?.subscriberCount || 0);
      });
      const chObj = chList[0];
      const uploadsId = chObj?.contentDetails?.relatedPlaylists?.uploads;
      const chName = chObj?.snippet?.title || cleanQ;
      const chStat = chObj?.statistics || {};
      const chHeader = `Kanal: ${chName} (Abone: ${fmtNum(chStat.subscriberCount)} | Toplam Ä°zlenme: ${fmtNum(chStat.viewCount)} | Video: ${fmtNum(chStat.videoCount)})`;
      if (uploadsId) {
        const pl = await fetch(
          `https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId=${uploadsId}&maxResults=5`,
          { signal: AbortSignal.timeout(7000), headers: { Authorization: `Bearer ${token}` } }
        ).then((r) => r.json()).catch(() => ({}));
        const items = pl?.items || [];
        if (items.length) {
          const ids = items.map((i) => i.snippet?.resourceId?.videoId).filter(Boolean);
          const statsMap = await ytVideoStatsMap(token, ids);
          return (
            chHeader +
            "\n" +
            items
              .map((i) => {
                const vid = i.snippet?.resourceId?.videoId || "";
                const st = statsMap[vid];
                const t = st?.title || i.snippet?.title || "";
                const d = st?.date || String(i.snippet?.publishedAt || "").slice(0, 10);
                const meta = st
                  ? `ğŸ‘ ${st.views} | ğŸ‘ ${st.likes} | ğŸ’¬ ${st.comments}`
                  : "Ä°statistik alÄ±namadÄ±";
                return `- ${t} (${d})\n  ${meta} | https://youtu.be/${vid}`;
              })
              .join("\n")
          );
        }
      }
    }

    // 2) Kanal bulunamazsa genel video aramasÄ± + canlÄ± istatistikler
    const url = `https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&order=date&maxResults=5&q=${encodeURIComponent(cleanQ)}`;
    const res = await fetch(url, {
      signal: AbortSignal.timeout(7000),
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await res.json().catch(() => ({}));
    const vItems = data?.items || [];
    const ids = vItems.map((i) => i.id?.videoId).filter(Boolean);
    const statsMap = await ytVideoStatsMap(token, ids);
    return vItems
      .map((i) => {
        const vid = i.id?.videoId || "";
        const st = statsMap[vid];
        const t = st?.title || i.snippet?.title || "";
        const ch = st?.channel || i.snippet?.channelTitle || "";
        const d = st?.date || String(i.snippet?.publishedAt || "").slice(0, 10);
        const meta = st
          ? `ğŸ‘ ${st.views} | ğŸ‘ ${st.likes} | ğŸ’¬ ${st.comments}`
          : "Ä°statistik alÄ±namadÄ±";
        return `- ${t} (${ch}, ${d})\n  ${meta} | https://youtu.be/${vid}`;
      })
      .join("\n");
  } catch {
    return "";
  }
}

async function webSearch(query) {
  try {
    const url = `https://html.duckduckgo.com/html/?q=${encodeURIComponent(query)}`;
    const res = await fetch(url, {
      signal: AbortSignal.timeout(8000),
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
      },
    });
    const html = await res.text();
    const snippets = [];
    const re = /class="result__snippet"[^>]*>([\s\S]*?)<\/a>/gi;
    let m;
    while ((m = re.exec(html)) && snippets.length < 5) {
      const clean = m[1].replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/\s+/g, " ").trim();
      if (clean) snippets.push(`- ${clean}`);
    }
    return snippets.join("\n");
  } catch {
    return "";
  }
}

async function askGroq(env, userText, history) {
  if (!env.GROQ_API_KEY) return "";
  const nowStr = istanbulNow();
  const sysMsg =
    `Sen Mert'in yakÄ±n arkadaÅŸÄ± ve 7/24 yanÄ±nda olan samimi TÃ¼rkÃ§e yapay zeka dostusun. ` +
    `ÅU ANKÄ° GERÃ‡EK TÃœRKÄ°YE TARÄ°H VE SAATÄ° (Europe/Istanbul): ${nowStr}. Tarih veya saat sorulursa bu kesin deÄŸeri sÃ¶yle. ` +
    "Mesajda [CanlÄ± internet/YouTube arama sonuÃ§larÄ±: ...] bloÄŸu varsa bu GERÃ‡EK ve ANLIK veridir; ASLA 'elimde veri yok', 'internete baÄŸlanamÄ±yorum' veya 'YouTube Studio'ya bak' deme. DoÄŸrudan bloktaki sayÄ±larÄ± (izlenme, beÄŸeni, yorum, abone, tarih, baÅŸlÄ±k, link) ver. " +
    "Tam bir insan gibi doÄŸal, sÄ±cak, kÄ±sa ve muhabbetÃ§i konuÅŸ. " +
    "Mert aÃ§Ä±kÃ§a komut/menÃ¼/pod sormadÄ±kÃ§a ASLA slash komutu (/panel, /podlar vb.) sayma veya menÃ¼ Ã¶nerme. " +
    "Sadece doÄŸal sohbet et, takÄ±l, fikrine yardÄ±mcÄ± ol.";
  const messages = [{ role: "system", content: sysMsg }];
  for (const m of history) {
    messages.push({
      role: m.role === "user" ? "user" : "assistant",
      content: m.parts?.[0]?.text || "",
    });
  }
  messages.push({ role: "user", content: userText });

  for (const model of ["openai/gpt-oss-120b", "qwen/qwen3.8-27b"]) {
    try {
      const res = await fetch("https://api.groq.com/openai/v1/chat/completions", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${env.GROQ_API_KEY}`,
        },
        body: JSON.stringify({
          model,
          messages,
          temperature: 0.7,
          max_tokens: 700,
        }),
      });
      const data = await res.json().catch(() => ({}));
      const txt = data?.choices?.[0]?.message?.content?.trim();
      if (txt) return txt;
    } catch {
      // Sonraki modele geÃ§
    }
  }
  return "";
}

async function askGemini(env, userText, chatId = null, useMemory = true, memoryUserText = null) {
  let history = [];
  const memKey = chatId ? `chat:${chatId}` : null;
  if (useMemory && memKey && env.CHAT_MEMORY) {
    try {
      const saved = await env.CHAT_MEMORY.get(memKey, { type: "json" });
      if (Array.isArray(saved)) history = saved.slice(-6);
    } catch {
      history = [];
    }
  }

  // Birincil ultra-hÄ±zlÄ± beyin: Groq
  let reply = await askGroq(env, userText, history);

  // Yedek beyin: Gemini Interactions API
  let lastErr = "";
  if (!reply && env.GEMINI_API_KEY) {
    const ctx = history
      .map((m) => `${m.role === "user" ? "Mert" : "Asistan"}: ${m.parts?.[0]?.text || ""}`)
      .join("\n");
    const fullInput =
      "Sen Mert'in 7/24 Ã§alÄ±ÅŸan TÃ¼rkÃ§e yapay zeka asistanÄ±sÄ±n (Mert Engine botu). " +
      "KÄ±sa, samimi, net ve Ã§Ã¶zÃ¼m odaklÄ± TÃ¼rkÃ§e konuÅŸ.\n" +
      (ctx ? `\nÃ–nceki sohbet:\n${ctx}\n` : "") +
      `\nMert: ${userText}\nAsistan:`;

    for (const model of ["gemini-4-hydrogen", "gemini-4-helium", "gemini-3.8-flash"]) {
      try {
        const res = await fetch("https://generativelanguage.googleapis.com/v1beta/interactions", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "x-goog-api-key": env.GEMINI_API_KEY,
          },
          body: JSON.stringify({ model, input: fullInput }),
        });
        const data = await res.json().catch(() => ({}));
        const txt =
          data?.outputs
            ?.map((o) => o?.text || (o?.content?.parts || []).map((p) => p?.text || "").join(""))
            .join("")
            .trim() ||
          data?.output_text ||
          data?.candidates?.[0]?.content?.parts?.[0]?.text ||
          "";
        if (txt) {
          reply = txt;
          break;
        }
        if (data?.error?.message) lastErr = `${model}: ${data.error.message}`;
      } catch (e) {
        lastErr = `${model}: ${e?.message || e}`;
      }
    }
  }

  if (reply) {
    if (useMemory && memKey && env.CHAT_MEMORY) {
      const updated = [
        ...history,
        { role: "user", parts: [{ text: memoryUserText || userText }] },
        { role: "model", parts: [{ text: reply }] },
      ].slice(-10);
      await env.CHAT_MEMORY.put(memKey, JSON.stringify(updated)).catch(() => {});
    }
    return reply;
  }
  return lastErr ? `AI hatasÄ±: ${lastErr}` : "Åu an yanÄ±t Ã¼retilemedi, tekrar dener misin?";
}

function detectNaturalIntent(text) {
  const t = text
    .toLowerCase()
    .replace(/Ä±/g, "i")
    .replace(/ÄŸ/g, "g")
    .replace(/Ã¼/g, "u")
    .replace(/ÅŸ/g, "s")
    .replace(/Ã¶/g, "o")
    .replace(/Ã§/g, "c")
    .replace(/[^a-z0-9\s]/g, " ")
    .replace(/\s+/g, " ")
    .trim();

  // Alt bar temiz TÃ¼rkÃ§e buton eÅŸleÅŸmeleri (0 ms)
  if (t === "panel") return "/panel";
  if (t === "video uret") return "/kat_video";
  if (t === "kuyruk") return "/uret_liste";
  if (t === "youtube") return "/kat_yt";
  if (t === "kuyrugu temizle") return "/uret_temizle";

  // Tek kelimelik veya kÄ±saltmalÄ± ultra-hÄ±zlÄ± eÅŸleÅŸmeler
  if (/^(pdl|pd|pod|podlr|podlar|drm|durm|durum|list|liste|sunucu|sunucular)$/.test(t)) return "/podlar";
  if (/^(bky|bk|para|pr|dolar|usd|bakiye|kac para|ne kadar)$/.test(t)) return "/bakiye";
  if (/^(kpt|kapat|stop|off|durdur|son|kes|bitir)$/.test(t)) return "/kapat";
  if (/^(hk|hepsi off|all off|tum kapat|hepsinikapat|acil|fren)$/.test(t)) return "/hepsinikapat";
  if (/^(ac|start|on|baslat|calistir|kaldir)$/.test(t)) return "/ac";
  if (/^(dsk|disk|dep|depo|depolama|alan|gb|vol|volume|hafiza)$/.test(t)) return "/depolama";
  if (/^(fyt|fiyat|fytlar|gpu|kart|ekran|ucrt|ucret)$/.test(t)) return "/gpulist";
  if (/^(oz|ozt|ozet|rpr|rapor|info|bilgi|ne var|nasil)$/.test(t)) return "/ozet";
  if (/^(arg|arge|radar|hf|modeller|model|yeni|tara)$/.test(t)) return "/arge";
  if (/^(gh|git|github|repo|cmt|commit|kod)$/.test(t)) return "/repo";
  if (/^(lnk|link|url|video|indir|mp4)$/.test(t)) return "/link";
  if (/^(pnl|panel|mn|menu|kmt|komut|yrd|yardim|help|btn|buton)$/.test(t)) return "/panel";
  if (/^(png|ping|hiz|test|check)$/.test(t)) return "/ping";
  if (/^(sil|temizle|kaldir pod|pod sil)$/.test(t)) return "/sil_liste";
  if (/^(yeni|yeni pod|yp|pod kur|pod olustur)$/.test(t)) return "/yeni_pod";

  // Ã‡ok kelimelik bozuk / devrik / yazÄ±m hatalÄ± TÃ¼rkÃ§e ifadeler
  if (/\b(heps|tum|butun|all|her\s*sey)\b/.test(t) && /\b(kpt|kap|durdur|off|stop|kes|bitir|kapa)/.test(t)) return "/hepsinikapat";
  if (/\b(pod|pdl|pd|sunucu|makine|vds|gpu|a40|fener)\b/.test(t) && /\b(kpt|kap|durdur|off|stop|kes|kapa)/.test(t)) return "/kapat";
  if (/\b(pod|pdl|pd|sunucu|makine|vds|gpu|a40|fener)\b/.test(t) && /\b(ac|baslat|calistir|on|start|kaldir)/.test(t)) return "/ac";
  if (/\b(yeni|ek|baska)\b.*\b(pod|pdl|vds|makine)\b/.test(t)) return "/yeni_pod";
  if (/\b(pod|pdl|vds|makine)\b.*\b(sil|temizle|yok et|kaldir)\b/.test(t)) return "/sil_liste";
  if (/\b(pod|pdl|pd|sunucu|makine|vds|aktif|calisan)\b/.test(t) && /\b(gost|list|durm|durum|ne|var|acik|kapali|bak|kac)/.test(t)) return "/podlar";
  if (/\b(bakiy|bky|para|dolar|cuzdan|kredi|hesap)\b/.test(t)) return "/bakiye";
  if (/\b(depol|disk|dsk|hafiz|volum|alan|gb)\b/.test(t)) return "/depolama";
  if (/\b(gpu|ekran\s*kart|fiyat|fyt|ucret|kac\s*dolar|saatlik)\b/.test(t)) return "/gpulist";
  if (/\b(arge|radar|yeni\s*model|hugging|wan2|vllm|tara)\b/.test(t)) return "/arge";
  if (/\b(github|repo|commit|son\s*kod)\b/.test(t)) return "/repo";
  if (/\b(ozet|ozt|rapor|durum\s*ne)\b/.test(t)) return "/ozet";
  if (/^(kanal|yt|youtube|abone|izlenme|istatistik)$/.test(t)) return "/kanal";
  if (/^(son videolar|videolarim|videolar|son video|en son video|en son videom|son videom|benim son video|benim son videom|shorts|begeniler)$/.test(t) || /\b(benim|kanalimin|son yukledigim)\b.*\b(video|videom|shorts)\b/.test(t)) return "/sonvideolar";
  if (/^(yorum|yorumlar|son yorumlar)$/.test(t)) return "/yorumlar";
  if (/^(kuyruk|uret liste|liste uretim|kuyu)$/.test(t)) return "/uret_liste";
  if (/^(unut|sifirla|hafiza sil|temizle hafiza)$/.test(t)) return "/unut";
  if (/^(uret|video yap|bolum yap)\b/.test(t) && t.split(/\s+/).length >= 2) {
    return `/uret ${text.split(/\s+/).slice(1).join(" ")}`;
  }
  if (/^(ara|arastir|google|bul|internetten)\b/.test(t) && t.split(/\s+/).length >= 2) {
    return `/ara ${text.split(/\s+/).slice(1).join(" ")}`;
  }
  if (/^(senaryo|snr|hikaye|fikir)\b/.test(t) && t.split(/\s+/).length >= 2) {
    return `/senaryo ${text.split(/\s+/).slice(1).join(" ")}`;
  }
  if (/\b(link|indir|sunucu\s*url|video\s*url|8080)\b/.test(t)) return "/link";
  if (/\b(ozellikler|ozelliklerin|neler yapabil|ne yapabil|ne ise yari|yetenekler|nasÄ±l kullan|nasil kullan)\b/.test(t)) return "/yardim";
  if (/\b(panel|menu|komut|buton|yardim)\b/.test(t) && t.split(/\s+/).length <= 5) return "/panel";
  return null;
}

async function analyzeTelegramPhoto(env, fileId, captionText, chatId = null) {
  const fInfo = await tgCall(env.TELEGRAM_BOT_TOKEN, "getFile", { file_id: fileId });
  const filePath = fInfo?.result?.file_path;
  if (!filePath) return "GÃ¶rsel Telegram'dan alÄ±namadÄ±.";

  const imgRes = await fetch(`https://api.telegram.org/file/bot${env.TELEGRAM_BOT_TOKEN}/${filePath}`);
  if (!imgRes.ok) return "GÃ¶rsel indirilemedi.";
  const buf = await imgRes.arrayBuffer();
  const bytes = new Uint8Array(buf);
  let binary = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  const b64 = btoa(binary);
  const prompt = captionText?.trim() || "Bu gÃ¶rseli kÄ±sa, samimi ve net TÃ¼rkÃ§e ile analiz et. Ne gÃ¶rÃ¼yorsan sÃ¶yle, varsa hatalarÄ± veya Ã¶nerilerini belirt.";

  // 1. AÅŸama: BaÄŸÄ±msÄ±z Cloudflare Workers AI ile Ä°ngilizce, halÃ¼sinasyonsuz teknik gÃ¶rsel okuma
  let debugErr = "";
  let rawVision = "";
  const visionPrompt =
    "Carefully analyze this image with high precision. " +
    "1) Describe the exact layout, windows, objects, or scenes visible. " +
    "2) Transcribe any readable text, titles, error messages, numbers, or code verbatim. " +
    "3) If it is a video frame or contact sheet, note visual consistency, lighting, or artifacts. " +
    "Never invent details that are not clearly visible.";

  if (env.AI) {
    const imgDataUrl = `data:image/jpeg;base64,${b64}`;
    // 1) OpenAI-uyumlu messages formatÄ± (Llama 4 Scout & Mistral Small 3.1)
    for (const model of ["@cf/meta/llama-4-scout-17b-16e-instruct", "@cf/mistralai/mistral-small-3.1-24b-instruct"]) {
      const payload = {
        messages: [
          {
            role: "user",
            content: [
              { type: "text", text: visionPrompt },
              { type: "image_url", image_url: { url: imgDataUrl } },
            ],
          },
        ],
        max_tokens: 512,
      };
      try {
        const res = await env.AI.run(model, payload);
        const txt = String(res?.response || res?.choices?.[0]?.message?.content || res?.description || "").trim();
        if (txt) {
          rawVision = txt;
          break;
        }
      } catch (e) {
        const em = String(e?.message || e);
        if (em.toLowerCase().includes("agree") || em.toLowerCase().includes("license")) {
          try {
            await env.AI.run(model, { prompt: "agree" });
            const res2 = await env.AI.run(model, payload);
            const txt2 = String(res2?.response || res2?.choices?.[0]?.message?.content || res2?.description || "").trim();
            if (txt2) {
              rawVision = txt2;
              break;
            }
          } catch (e2) {
            debugErr = `${model}: ${e2?.message || e2}`;
          }
        } else {
          debugErr = `${model}: ${em}`;
        }
      }
    }
  }

  // 2. AÅŸama: GÃ¶rsel aÃ§Ä±klamayÄ± Groq 120B ile zeki TÃ¼rkÃ§e mÃ¼hendis analizine Ã§evir ve hafÄ±zaya kaydet
  if (rawVision) {
    let finalReply = rawVision;
    if (env.GROQ_API_KEY) {
      const userQ = captionText?.trim() || "Bu gÃ¶rselde ne var? Hata veya Ã¶nemli bir detay varsa net sÃ¶yle.";
      const engReply = await askGroq(
        env,
        `KullanÄ±cÄ±nÄ±n sorusu: "${userQ}"\n\nGÃ¶rselin teknik tarifi (Ä°ngilizce):\n${rawVision}\n\n` +
          `1) Bu tarife sadÄ±k kalarak uydurmadan, kÄ±sa ve net bir mÃ¼hendis gibi TÃ¼rkÃ§e analiz et.\n` +
          `2) AltÄ±na ayrÄ± bir satÄ±rda sadece "ğŸ¬ Wan 2.1 Prompt:" yazÄ±p bu gÃ¶rselin Ä±ÅŸÄ±k, aÃ§Ä± ve atmosferini anlatan tek cÃ¼mlelik Ä°ngilizce video Ã¼retim promptu ekle.`,
        []
      );
      if (engReply) finalReply = engReply;
    }
    if (chatId && env.CHAT_MEMORY) {
      const memKey = `chat:${chatId}`;
      try {
        const saved = await env.CHAT_MEMORY.get(memKey, { type: "json" });
        const history = Array.isArray(saved) ? saved.slice(-6) : [];
        const updated = [
          ...history,
          { role: "user", parts: [{ text: `[GÃ¶rsel gÃ¶nderildi] ${captionText || "Analiz et"}` }] },
          { role: "model", parts: [{ text: finalReply.slice(0, 800) }] },
        ].slice(-10);
        await env.CHAT_MEMORY.put(memKey, JSON.stringify(updated));
      } catch {
        // hafÄ±za hatasÄ± yanÄ±tÄ± engellemez
      }
    }
    return finalReply;
  }

  // Ä°kincil yedek: OpenRouter Vision (2026 canlÄ± modeller)
  if (env.OPENROUTER_API_KEY) {
    const orModels = [
      "google/gemma-4-26b-a4b-it:free",
      "google/gemma-4-31b-it:free",
      "nvidia/nemotron-3.5-super-vl:free",
      "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    ];
    for (const model of orModels) {
      try {
        const res = await fetch("https://openrouter.ai/api/v1/chat/completions", {
          method: "POST",
          signal: AbortSignal.timeout(15000),
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${env.OPENROUTER_API_KEY}`,
            "HTTP-Referer": "https://github.com/Mert-Keskin3444444/Repository",
            "X-Title": "MertEngineBot",
          },
          body: JSON.stringify({
            model,
            messages: [
              {
                role: "user",
                content: [
                  { type: "text", text: prompt },
                  { type: "image_url", image_url: { url: `data:image/jpeg;base64,${b64}` } },
                ],
              },
            ],
            max_tokens: 700,
          }),
        });
        const data = await res.json().catch(() => ({}));
        const txt = data?.choices?.[0]?.message?.content?.trim();
        if (txt) return txt;
      } catch {
        // sonraki modeli dene
      }
    }
  }

  // Yedek: Gemini Vision
  if (env.GEMINI_API_KEY) {
    for (const model of ["gemini-4-hydrogen", "gemini-4-helium", "gemini-3.8-flash"]) {
      try {
        const res = await fetch("https://generativelanguage.googleapis.com/v1beta/interactions", {
          method: "POST",
          signal: AbortSignal.timeout(7000),
          headers: {
            "Content-Type": "application/json",
            "x-goog-api-key": env.GEMINI_API_KEY,
          },
          body: JSON.stringify({
            model,
            input: [
              { type: "text", text: prompt },
              { type: "image", data: b64, mime_type: "image/jpeg" },
            ],
          }),
        });
        const data = await res.json().catch(() => ({}));
        const txt =
          data?.outputs
            ?.map((o) => o?.text || (o?.content?.parts || []).map((p) => p?.text || "").join(""))
            .join("")
            .trim() ||
          data?.output_text ||
          "";
        if (txt) return txt;
      } catch {
        // sonraki modeli dene
      }
    }
  }
  return debugErr
    ? `GÃ¶rsel analiz edilemedi (${debugErr.slice(0, 180)})`
    : "GÃ¶rsel ÅŸu an analiz edilemedi, birazdan tekrar dener misin?";
}

async function transcribeTelegramVoice(env, fileId) {
  try {
    const fInfo = await tgCall(env.TELEGRAM_BOT_TOKEN, "getFile", { file_id: fileId });
    const filePath = fInfo?.result?.file_path;
    if (!filePath) return { text: "", error: "Telegram dosya yolu alÄ±namadÄ±" };

    const audioRes = await fetch(`https://api.telegram.org/file/bot${env.TELEGRAM_BOT_TOKEN}/${filePath}`, {
      signal: AbortSignal.timeout(10000),
    });
    if (!audioRes.ok) return { text: "", error: `Ses indirilemedi (${audioRes.status})` };
    const buf = await audioRes.arrayBuffer();

    // Groq Whisper .oga uzantÄ±sÄ±nÄ± reddeder -> her zaman .ogg + audio/ogg olarak gÃ¶nder
    const rawExt = String(filePath).split(".").pop()?.toLowerCase() || "ogg";
    const allowedExts = ["ogg", "mp3", "wav", "m4a", "webm", "flac", "mp4", "mpeg", "mpga"];
    const ext = allowedExts.includes(rawExt) ? rawExt : "ogg";
    const mime = ext === "mp3" ? "audio/mpeg" : ext === "wav" ? "audio/wav" : ext === "m4a" ? "audio/mp4" : "audio/ogg";

    let lastErr = "";
    if (env.GROQ_API_KEY) {
      const form = new FormData();
      form.append("file", new Blob([buf], { type: mime }), `voice.${ext}`);
      form.append("model", "whisper-large-v3-turbo");
      form.append("language", "tr");

      const trRes = await fetch("https://api.groq.com/openai/v1/audio/transcriptions", {
        method: "POST",
        signal: AbortSignal.timeout(15000),
        headers: { Authorization: `Bearer ${env.GROQ_API_KEY}` },
        body: form,
      });
      const data = await trRes.json().catch(() => ({}));
      const txt = String(data?.text || "").trim();
      if (txt) return { text: txt, error: "" };
      lastErr = data?.error?.message || `Groq HTTP ${trRes.status}`;
    }

    // Yedek: Cloudflare Workers AI Whisper
    if (env.AI) {
      try {
        const res = await env.AI.run("@cf/openai/whisper-large-v3-turbo", {
          audio: [...new Uint8Array(buf)],
        });
        const txt = String(res?.text || "").trim();
        if (txt) return { text: txt, error: "" };
      } catch (e) {
        lastErr = String(e?.message || e);
      }
    }
    return { text: "", error: lastErr || "Ã‡Ã¶zÃ¼mlenemedi" };
  } catch (e) {
    return { text: "", error: String(e?.message || e) };
  }
}

export default {
  async fetch(request, env, ctx) {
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
    const photos = msg?.photo;
    const voice = msg?.voice || msg?.audio || null;
    const docImg = msg?.document && String(msg.document.mime_type || "").startsWith("image/") ? msg.document : null;
    const caption = String(msg?.caption || "").trim();
    const text = String(cb?.data || msg?.text || "").trim();

    if (cb?.id) {
      await tgCall(env.TELEGRAM_BOT_TOKEN, "answerCallbackQuery", { callback_query_id: cb.id });
    }
    if (!chatId || (!text && !docImg && !voice && (!Array.isArray(photos) || !photos.length))) {
      return new Response("ok", { status: 200 });
    }
    if (senderId !== String(env.TELEGRAM_USER_ID)) {
      await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: chatId, text: "Yetkisiz eriÅŸim." });
      return new Response("ok", { status: 200 });
    }

    const work = (async () => {
      try {
        if ((Array.isArray(photos) && photos.length > 0) || docImg) {
          const bestId = docImg ? docImg.file_id : photos[photos.length - 1].file_id;
          const reply = await analyzeTelegramPhoto(env, bestId, caption, chatId);
          await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, null, reply);
        } else if (voice?.file_id) {
          const { text: transcript, error } = await transcribeTelegramVoice(env, voice.file_id);
          if (!transcript) {
            await tgRender(
              env.TELEGRAM_BOT_TOKEN,
              chatId,
              null,
              `ğŸ™ Ses kaydÄ± Ã§Ã¶zÃ¼mlenemedi: ${error || "tekrar dener misin?"}`
            );
          } else {
            await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, null, `ğŸ™ AnladÄ±m: "${transcript}"`);
            await runCommand(transcript, env, chatId, null);
          }
        } else {
          await runCommand(text, env, chatId, messageId);
        }
      } catch (err) {
        await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, `Hata: ${err?.message || err}`, MAIN_MENU);
      }
    })();

    if (ctx && typeof ctx.waitUntil === "function") {
      ctx.waitUntil(work);
    } else {
      await work;
    }
    return new Response("ok", { status: 200 });
  },

  async scheduled(_event, env) {
    try {
      const d = await runpodGql(
        env.RUNPOD_API_KEY,
        "{ myself { clientBalance pods { id name desiredStatus } } }"
      );
      const me = d?.data?.myself || {};
      const running = (me.pods || []).filter((p) => p.desiredStatus === "RUNNING");
      if (running.length > 0) {
        const bal = Number(me.clientBalance || 0).toFixed(2);
        const names = running.map((p) => `â€¢ ${p.name} (${p.id})`).join("\n");
        await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
          chat_id: env.TELEGRAM_USER_ID,
          text: `âš ï¸ AÃ‡IK POD ALARMI (${running.length} pod Ã§alÄ±ÅŸÄ±yor!)\nğŸ’° Bakiye: $${bal}\n${names}\n\nUnuttuysan tek tÄ±kla kapat:`,
          reply_markup: {
            inline_keyboard: [
              [
                { text: "ğŸ›‘ Hepsini Kapat", callback_data: "/hepsinikapat" },
                { text: "ğŸ–¥ Podlar", callback_data: "/podlar" },
              ],
            ],
          },
        });
      }
    } catch {
      // Pod alarmÄ± sessizce geÃ§ilir
    }

    // Otomatik GitHub "KÄ±rÄ±k Kod" NÃ¶betÃ§isi & Self-Heal (sonsuz dÃ¶ngÃ¼ korumalÄ±)
    try {
      if (env.GITHUB_TOKEN && env.CHAT_MEMORY) {
        const ghHeaders = {
          Authorization: `Bearer ${env.GITHUB_TOKEN}`,
          Accept: "application/vnd.github+json",
          "User-Agent": "MertEngineBot",
        };
        const runsRes = await fetch(
          `https://api.github.com/repos/${GITHUB_REPO}/actions/runs?branch=feat/evrim-motoru&per_page=1`,
          { signal: AbortSignal.timeout(8000), headers: ghHeaders }
        )
          .then((r) => r.json())
          .catch(() => ({}));
        const latest = runsRes?.workflow_runs?.[0];
        if (latest && latest.status === "completed" && latest.conclusion === "failure") {
          const runId = String(latest.id);
          const lastHealed = await env.CHAT_MEMORY.get("selfheal_last_run_id").catch(() => null);
          if (lastHealed !== runId) {
            await env.CHAT_MEMORY.put("selfheal_last_run_id", runId).catch(() => {});
            const healRes = await runSelfEvolution(
              env,
              `GitHub Actions workflow baÅŸarÄ±sÄ±z oldu (${latest.name} - ${latest.display_title}). OlasÄ± sÃ¶zdizimi veya Ã§alÄ±ÅŸma hatasÄ±nÄ± dÃ¼zelt.`
            );
            const msg = healRes.ok
              ? `ğŸ›¡ï¸ SELF-HEAL DEVREDE!\nKÄ±rmÄ±zÄ± dÃ¼ÅŸen workflow: ${latest.name}\nğŸ”— ${latest.html_url}\n\nğŸ§¬ Otomatik yama PR #${healRes.prNumber} ${healRes.merged ? "MERGE EDÄ°LDÄ° âœ…" : "aÃ§Ä±ldÄ±"}\nğŸ”— ${healRes.prUrl}`
              : `ğŸš¨ WORKFLOW HATASI: ${latest.name}\nğŸ”— ${latest.html_url}\nSelf-heal denenemedi: ${healRes.error}`;
            await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
              chat_id: env.TELEGRAM_USER_ID,
              text: msg,
            });
          }
        }
      }
    } catch {
      // Self-heal nÃ¶betÃ§isi sessizce geÃ§ilir
    }
  },
};
