/**
 * Web sitesi (/site/): Telegram panelinin tarayıcıdaki eşi. Sayfa dosyaları public/site içindedir; bu dosya yalnız
 * giriş ve veri uçlarıdır. İş mantığı burada tekrarlanmaz: düğmeler Telegram'daki komutların aynısını çalıştırır,
 * bot anahtarı yerine verilen yakalayıcı mesajı sohbete değil siteye döndürür (bkz. tgCall).
 *
 * Giriş: Telegram içinden açılınca Telegram'ın imzası, tarayıcıda /site komutunun verdiği tek kullanımlık bağlantı.
 * Adres herkese açıktır: girişsiz hiçbir uç veri vermez, hiçbir komut çalışmaz.
 */
import { ALANLAR, ayarlar, duzenlemeYaniti, hesap, kanalOku, kisa, ortalama, sonVideolar, uretiyorMu, yuzde } from "./panel.js";

export const SITE_ADRESI = "https://mert-engine-telegram.itiraf814-ed1.workers.dev/site/";
const OTURUM_SN = 30 * 86400;
const BAGLANTI_SN = 600;
const TELEGRAM_IMZA_SN = 3600;

const KIMLIK = "[\\w-]{1,40}";
const VIDEO = "[\\w-]{11}";
// Siteden çalışabilecek komutların tamamı. Listede olmayan (pod silme, kod değiştirme...) reddedilir.
const IZINLI = [
  `/is_tasi ${KIMLIK} (bas|yukari|asagi)`, `/is_kalite ${KIMLIK} (720p60|1080p60|4K60)`, `/uret_sil ${KIMLIK}`, "/uret_temizle evet",
  `/uret_yenile ${KIMLIK}`, "/uret_baslat", `/tekrar ${KIMLIK}`, `/devam ${KIMLIK}`, `/yukle_tekrar ${KIMLIK}`,
  `/kapat ${KIMLIK} evet`, "/hepsinikapat", "/link", "/sistem", "/yayin_mod (auto|manuel)", "/otofabrika (ac [135]|kapat)",
  `/yayinla ${VIDEO}`, `/yt_gizle ${VIDEO} evet`, `/zamanla ${VIDEO} (iptal|\\d{10})`,
  "/(rapor_ayar|hatirlat) (9|12|18|21|kapat)", "/uyari (1|2|5|10|kapat)",
].map((k) => new RegExp(`^${k}$`));
const BASARISIZ = /^(❌|⚠️|⏳|🚨|🔴|Hata)|yenilenemedi|bağlanılamadı|yanıt vermiyor|artık (yok|kuyrukta değil)|^Kuyruk boş|bulunamadı/;

const yanit = (veri, status = 200) => Response.json(veri, { status, headers: { "Cache-Control": "no-store" } });
const duz = (x) => String(x || "").replace(/<[^>]+>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").trim();
const simdiSn = () => Math.floor(Date.now() / 1000);

async function hmac(anahtar, metin) {
  const enc = new TextEncoder();
  const k = await crypto.subtle.importKey("raw", typeof anahtar === "string" ? enc.encode(anahtar) : anahtar, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(metin)));
}
const hex = (b) => [...b].map((x) => x.toString(16).padStart(2, "0")).join("");
const imza = async (env, tur, metin) => hex(await hmac(env.TELEGRAM_BOT_TOKEN, `mert-site-${tur}:${metin}`));

// ───────── Giriş ─────────
/** 10 dakika geçerli, tek kullanımlık giriş adresi. Kod # işaretinden sonradır: sunucu kaydına ve önizlemeye düşmez. */
export async function girisBaglantisi(env) {
  const govde = `${simdiSn() + BAGLANTI_SN}.${hex(crypto.getRandomValues(new Uint8Array(12)))}`;
  return `${SITE_ADRESI}#giris=${govde}.${await imza(env, "giris", govde)}`;
}

async function oturumAc(env) {
  const son = simdiSn() + OTURUM_SN;
  return `${son}.${await imza(env, "oturum", son)}`;
}

async function oturumGecerli(env, request) {
  const [, son, i] = (request.headers.get("authorization") || "").match(/^Bearer (\d{10})\.([0-9a-f]{64})$/) || [];
  return Boolean(son) && Number(son) > simdiSn() && i === (await imza(env, "oturum", son));
}

async function koduKullan(env, kod) {
  const [, govde, son, i] = String(kod || "").match(/^((\d{10})\.[0-9a-f]{24})\.([0-9a-f]{64})$/) || [];
  if (!govde || Number(son) <= simdiSn() || i !== (await imza(env, "giris", govde))) return false;
  const iz = `site_kod:${govde}`;
  if (await env.CHAT_MEMORY.get(iz)) return false;
  await env.CHAT_MEMORY.put(iz, "1", { expirationTtl: BAGLANTI_SN });
  return true;
}

/** Telegram'ın uygulama içi sayfaya verdiği imzalı kullanıcı bilgisi (core.telegram.org/bots/webapps). */
async function telegramKullanicisi(env, initData) {
  const p = new URLSearchParams(String(initData || ""));
  const verilen = p.get("hash");
  p.delete("hash");
  if (!verilen || simdiSn() - Number(p.get("auth_date") || 0) > TELEGRAM_IMZA_SN) return false;
  const metin = [...p].map(([k, v]) => `${k}=${v}`).sort().join("\n");
  if (verilen !== hex(await hmac(await hmac("WebAppData", env.TELEGRAM_BOT_TOKEN), metin))) return false;
  try {
    return String(JSON.parse(p.get("user")).id) === String(env.TELEGRAM_USER_ID);
  } catch {
    return false;
  }
}

/** /site komutu: Telegram içinde açan düğme ve tarayıcı için giriş bağlantısı. */
export async function siteKomutu(cmd, parts, o) {
  if (cmd !== "/site" && !(cmd === "/start" && parts[1] === "site")) return false;
  await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    text: "🌐 <b>MERT ENGINE SİTESİ</b>\nHer zaman açık, pod gerekmez.\n\nTarayıcı düğmesi seni şifresiz içeri alır: 10 dakika geçerli, bir kez kullanılır. Kimseyle paylaşma.",
    parse_mode: "HTML",
    reply_markup: {
      inline_keyboard: [[{ text: "⚡ Telegram'da Aç", web_app: { url: SITE_ADRESI } }], [{ text: "🖥 Tarayıcıda Aç", url: await girisBaglantisi(o.env) }]],
    },
  });
  return true;
}

// ───────── Okuma ─────────
async function durum(o) {
  const { env, a } = o;
  const oku = (k, v) => a.kvGet(env, k, v, "json");
  const [h, u, kuyruk, gecmis, mod, fabrika, kalan, plan, ayar, wiz, gunluk] = await Promise.all([
    hesap(o), oku("uretim_durum"), a.kuyrukOku(env), oku("uretim_gecmis", []), a.yayinModu(env), a.kvGet(env, "otofabrika_mode"),
    a.kvGet(env, "otofabrika_kalan", "0"), oku("yayin_plani", []), ayarlar(o), a.sihirbazAyar(env), oku("kanal_gunluk", []),
  ]);
  const uretiyor = uretiyorMu(u) && (!h || h.acik.length > 0); // pod kapandıysa son aşama artık geçerli değil
  return {
    uretim: uretiyor ? { id: u.id, baslik: u.baslik, asama: u.asama, ts: u.ts, yuzde: yuzde(u.asama) } : null,
    kuyruk: kuyruk.map((k) => ({
      id: k.id, baslik: k.baslik || kisa(k.konu, 90), konu: kisa(k.konu, 300), tarz: k.tarz || "", sure: k.sure || 15,
      res: k.cozunurluk || "720p60", yayin: k.yayin_turu || "short", hazir: Boolean(k.hazir_video), tahmin: ortalama(gecmis, k),
    })),
    gecmis,
    pod: h && {
      bakiye: h.bakiye,
      saatlik: h.saatlik,
      liste: h.pods.map((p) => ({
        id: p.id, ad: p.name, acik: p.desiredStatus === "RUNNING", gpu: p.machine?.gpuDisplayName || "GPU", ucret: Number(p.costPerHr || 0),
        acikSn: Number(p.runtime?.uptimeInSeconds || 0), yuk: p.runtime?.gpus?.[0] ? Number(p.runtime.gpus[0].gpuUtilPercent || 0) : null,
      })),
    },
    ort: ortalama(gecmis),
    mod,
    fabrika: fabrika === "on" ? Number(kalan) || 0 : 0,
    plan,
    ayar,
    wiz: { sure: wiz.sure, res: wiz.res, yayin: wiz.yayin },
    tarzlar: Object.entries(a.TARZLAR).map(([id, t]) => ({ id, ad: t.ad.replace(/^[^\p{L}\d]+/u, "") })),
    gunluk,
  };
}

async function kanal(o) {
  const token = await o.a.ytAccessToken(o.env);
  const k = token && (await kanalOku(o, token));
  if (!k) return { kanal: null, videolar: [] };
  const v = await sonVideolar(token, k.liste, 50);
  return {
    kanal: { ad: k.ad, abone: k.abone, izlenme: k.izlenme, video: k.video },
    videolar: v.map((x) => ({
      id: x.id, baslik: x.snippet?.title || "", aciklama: x.snippet?.description || "", ts: Date.parse(x.snippet?.publishedAt) || 0,
      resim: (x.snippet?.thumbnails?.maxres || x.snippet?.thumbnails?.high || x.snippet?.thumbnails?.default)?.url || "",
      gizlilik: x.status?.privacyStatus || "private", izlenme: Number(x.statistics?.viewCount || 0), begeni: Number(x.statistics?.likeCount || 0), yorum: Number(x.statistics?.commentCount || 0),
    })),
  };
}

// ───────── Yazma ─────────
/** Telegram'a gidecek mesajları toplayan ortam. Okuma çağrıları (getWebhookInfo) gerçekten yapılır. */
function yakalayan(o) {
  const mesajlar = [];
  const token = async (metod, veri) => {
    if (metod.startsWith("get")) return o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, metod, veri);
    if (veri?.text) mesajlar.push(duz(veri.text));
    return { ok: true, result: { message_id: 1 } };
  };
  return { mesajlar, o: { ...o, env: { ...o.env, TELEGRAM_BOT_TOKEN: token }, messageId: 1 } };
}
const sonuc = (mesajlar) => {
  const mesaj = mesajlar.at(-1) || "";
  return { ok: /^✅/.test(mesaj) || !BASARISIZ.test(mesaj), mesaj };
};

async function komut(o, metin) {
  if (!IZINLI.some((k) => k.test(metin))) return { ok: false, mesaj: "Bu işlem siteden yapılamaz." };
  const y = yakalayan(o);
  await o.a.dugmeCalistir(metin, y.o.env, o.chatId, 1);
  // Hiç yanıt yoksa çift basma kilidi devrededir: aynı işlem Telegram'dan ya da başka sekmeden sürüyor.
  return y.mesajlar.length ? sonuc(y.mesajlar) : { ok: false, mesaj: "Bu işlem zaten sürüyor, birazdan sonucu görünür." };
}

async function duzenle(o, { alan, id, metin }) {
  const t = Object.hasOwn(ALANLAR, alan) && ALANLAR[alan];
  if (!t || !/^[\w-]{1,40}$/.test(id) || !String(metin || "").trim()) return { ok: false, mesaj: "Boş bırakılamaz." };
  const y = yakalayan(o);
  if (!(await duzenlemeYaniti(y.o, `✏️ ${t.ad} • #${id}\n`, String(metin).trim()))) return { ok: false, mesaj: "Metin / işaretiyle başlayamaz." };
  return sonuc(y.mesajlar);
}

async function yeniVideo(o, g) {
  const { env, a } = o;
  if ((await a.kuyrukOku(env)).length >= 30) return { ok: false, mesaj: "Kuyruk dolu (30 iş). Önce birkaçını üret veya sil." };
  const kayitli = await a.sihirbazAyar(env);
  const res = ["720p60", "1080p60", "4K60"].includes(g.res) ? g.res : kayitli.res;
  let konu = String(g.konu || "").trim().slice(0, 1500);
  let tarz = Object.hasOwn(a.TARZLAR, g.tarz) ? g.tarz : "";
  let sure = [5, 10, 15, 20, 30].includes(g.sure) ? g.sure : kayitli.sure;
  let yayin = ["short", "video"].includes(g.yayin) ? g.yayin : kayitli.yayin;
  let neden = "";
  if (g.rastgele) ({ fikir: konu, tarz, sure, yayin, neden } = await a.ajansKarari(env, 8000, yayin));
  else {
    if (!konu) return { ok: false, mesaj: "Önce konuyu yaz." };
    // Seçimler Telegram'daki sihirbazla ortaktır; yalnız değişen yazılır (KV'nin günlük yazma sınırı var).
    for (const [k, v] of [["sure", sure], ["yayin", yayin]]) if (kayitli[k] !== v) await env.CHAT_MEMORY.put(`wiz_${k}`, String(v));
  }
  if (res !== kayitli.res) await env.CHAT_MEMORY.put("wiz_res", res);
  const ayar = { ...kayitli, sure, res, yayin, sahne: Math.ceil(sure / 5) };
  const paket = await a.uretimPaketi(env, konu, tarz, ayar);
  if (!paket) return { ok: false, mesaj: "Senaryo şu an tamamlanamadı, kuyruğa eklenmedi. Birazdan tekrar dene.", konu };
  const { is, sira } = await a.isEkle(env, konu, tarz, ayar, paket);
  return { ok: true, id: is.id, mesaj: `Kuyruğa eklendi, sıra ${sira}.`, neden, kusurlar: paket.kusurlar || [] };
}

/** /site/api isteklerini karşılar; başka yol için null döner. ortam: o'yu kuran işlev (panelOrtami). */
export async function siteIstegi(request, env, ortam) {
  const yol = new URL(request.url).pathname;
  if (request.method === "GET" && yol === "/") return Response.redirect(new URL("/site/", request.url).href, 302);
  if (!yol.startsWith("/site/api/")) return null;
  const uc = `${request.method} ${yol.slice(10)}`;
  const govde = request.method === "POST" ? (await request.json().catch(() => null)) || {} : {};
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_USER_ID) return yanit({ ok: false, mesaj: "Site ayarlı değil." }, 503);
  if (uc === "POST giris") {
    const gecerli = govde.telegram ? await telegramKullanicisi(env, govde.telegram) : await koduKullan(env, govde.kod);
    return gecerli ? yanit({ ok: true, oturum: await oturumAc(env) }) : yanit({ ok: false, mesaj: "Giriş geçersiz veya süresi dolmuş." }, 401);
  }
  if (!(await oturumGecerli(env, request))) return yanit({ ok: false, mesaj: "Giriş gerekli." }, 401);
  const o = ortam(env, env.TELEGRAM_USER_ID);
  const id = new URL(request.url).searchParams.get("id") || "";
  try {
    switch (uc) {
      case "GET durum":
        return yanit({ ok: true, ...(await durum(o)) });
      case "GET kanal":
        return yanit({ ok: true, ...(await kanal(o)) });
      case "GET is": {
        const is = (await o.a.kuyrukOku(env)).find((k) => String(k.id) === id);
        return is ? yanit({ ok: true, is }) : yanit({ ok: false, mesaj: "Bu iş artık kuyrukta değil." }, 404);
      }
      case "GET kayit": {
        const [yedek, tekrar] = await Promise.all([o.a.kvGet(env, `is_yedek:${id}`), o.a.kvGet(env, `yt_tekrar:${id}`)]);
        return yanit({ ok: true, yedek: Boolean(yedek), tekrar: Boolean(tekrar) });
      }
      case "POST komut":
        return yanit(await komut(o, String(govde.komut || "")));
      case "POST duzenle":
        return yanit(await duzenle(o, govde));
      case "POST yeni":
        return yanit(await yeniVideo(o, govde));
    }
    return yanit({ ok: false, mesaj: "Böyle bir uç yok." }, 404);
  } catch (h) {
    return yanit({ ok: false, mesaj: String(h?.message || h).slice(0, 300) }, 500);
  }
}
