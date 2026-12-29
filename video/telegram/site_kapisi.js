/**
 * Sitenin kapısı. Key'i olmayan yalnız key kutusunu görür: ne sayfa, ne betik, ne resim, ne de ses dosyası verilir.
 *
 * 👑 Kurucu bütün siteyi görür. 🛡 Admin ve 👤 kullanıcı key'iyle girer, yalnız kendi bölümünü görür (public/site/kisi).
 * Giriş: Telegram içinden açılınca Telegram'ın imzası, botun verdiği tek kullanımlık bağlantı ya da kişinin kendi key'i. Kurucunun key'i
 * sitede geçmez: başkasının eline geçse bile yalnız Mert'in Telegram hesabı içeri alır.
 * Oturum çerezdedir, betikler okuyamaz. Key kapanınca ya da süresi dolunca o key'le açılmış bütün tarayıcılar aynı anda dışarıda kalır.
 */
import { siteZiyaretcisi } from "./deneyen.js";
import { acikKey, kisiKaydi, kisininAcikKeyi, kurucuAcik, siteyeKeyle } from "./keyler.js";
import { BAGLANTI_SN, hex, hmac, imza, resimImzasi, simdiSn } from "./site_imza.js";

const OTURUM_SN = 3650 * 86400; // Mert: "girdim de sonsuz açık olsun oturum"; kapatmanın yolu /site cik
const CEREZ_SN = 400 * 86400; // tarayıcıların izin verdiği en uzun süre; her açılışta yenilenir
const TELEGRAM_IMZA_SN = 3600;
const CEREZ = "__Host-oturum";
const NESIL = "site_nesil"; // kurucunun tarayıcı oturumlarının sırası: "/site cik" artırır, eski sıranın imzası geçmez olur
const KISI_DOSYALARI = /^\/site\/(?:kisi\/kisi\.(?:css|js)|font\/[\w-]+\.woff2|ikon\.svg)$/;
const ORNEK_RESIM = /^\/site\/(altyazi\.jpg|tarz\/[a-z]+\.jpg)$/;

const CERCEVE = "base-uri 'none'; form-action 'none'; frame-ancestors 'self' https://web.telegram.org";
const GUVENLIK = { "Referrer-Policy": "strict-origin-when-cross-origin", "X-Content-Type-Options": "nosniff", "X-Robots-Tag": "noindex" };
const SITE_CSP = `default-src 'none'; script-src 'self' https://telegram.org; style-src 'self'; font-src 'self'; img-src 'self' data: https://i.ytimg.com https://i9.ytimg.com; connect-src 'self'; media-src 'self'; frame-src https://www.youtube-nocookie.com; ${CERCEVE}`;

// ───────── Oturum ─────────
const kurucuImzasi = async (env, son) => {
  const nesil = await env.CHAT_MEMORY.get(NESIL);
  return imza(env, "oturum", nesil ? `${son}:${nesil}` : son);
};
export const oturumlariKapat = (env) => env.CHAT_MEMORY.put(NESIL, String(Date.now()));
const kisiImzasi = (env, k) => imza(env, "kisi", `${k.id}:${k.kisi.id}:${k.girdi}`);

/** Çerez Telegram'ın web sürümündeki çerçevede de çalışsın diye SameSite=None'dır; başka sitenin bu çerezle iş yaptırmasını x-site başlığı önler. */
const cerez = (deger, sn = CEREZ_SN) => ({ "Set-Cookie": `${CEREZ}=${deger}; Path=/; Max-Age=${sn}; Secure; HttpOnly; SameSite=None; Partitioned` });
export const CIKIS = cerez("", 0);

/** Giriş yapanın çerezi. kim: girisYap'ın döndürdüğü { kurucu } ya da { k }. */
export async function oturumCerezi(env, { k }) {
  if (k) return cerez(`${k.id}.${await kisiImzasi(env, k)}`);
  const son = simdiSn() + OTURUM_SN;
  return cerez(`${son}.${await kurucuImzasi(env, son)}`);
}

/** İsteği yapan kim: { kurucu: true }, { k: key kaydı } ya da null. Kayıt okunamazsa hata fırlatır: oturum silinmesin. */
export async function oturumOku(request, env) {
  const veriUcu = new URL(request.url).pathname.startsWith("/site/api/");
  const cerezdeki = !veriUcu || request.headers.get("x-site") ? (request.headers.get("cookie") || "").match(new RegExp(`(?:^|;\\s*)${CEREZ}=([^;]*)`))?.[1] : "";
  const jeton = (request.headers.get("authorization") || "").match(/^Bearer (.+)$/)?.[1] || cerezdeki || "";
  const [, ad, verilen] = jeton.match(/^(\d{10}|[A-Z2-9]{5})\.([0-9a-f]{64})$/) || [];
  if (!ad) return null;
  if (ad.length === 10) return Number(ad) > simdiSn() && verilen === (await kurucuImzasi(env, ad)) ? { kurucu: true, jeton } : null;
  const k = await acikKey(env, ad);
  return k && verilen === (await kisiImzasi(env, k)) ? { k, jeton } : null;
}

// ───────── Giriş ─────────
/** Bağlantının sahibi: "kurucu" ya da key'li kişinin numarası; geçersizse null. */
async function koduKullan(env, kod) {
  const [, govde, son, sahip, i] = String(kod || "").match(/^((\d{10})\.[0-9a-f]{24}\.(kurucu|\d{1,20}))\.([0-9a-f]{64})$/) || [];
  if (!govde || Number(son) <= simdiSn() || i !== (await imza(env, "giris", govde))) return null;
  const iz = `site_kod:${govde}`;
  if (await env.CHAT_MEMORY.get(iz)) return null;
  await env.CHAT_MEMORY.put(iz, "1", { expirationTtl: BAGLANTI_SN });
  return sahip;
}

/** Telegram'ın uygulama içi sayfaya verdiği imzalı kullanıcı kaydı (core.telegram.org/bots/webapps); imza geçmezse null. */
async function telegramKullanicisi(env, initData) {
  const p = new URLSearchParams(String(initData || ""));
  const verilen = p.get("hash");
  p.delete("hash");
  if (!verilen || simdiSn() - Number(p.get("auth_date") || 0) > TELEGRAM_IMZA_SN) return null;
  const metin = [...p].map(([k, v]) => `${k}=${v}`).sort().join("\n");
  if (verilen !== hex(await hmac(await hmac("WebAppData", env.TELEGRAM_BOT_TOKEN), metin))) return null;
  try {
    return JSON.parse(p.get("user"));
  } catch {
    return null;
  }
}

/** { kurucu: true } ya da { k }; giremeyene { mesaj }, key'siz deneyense deneme: { kisi, ne, onemli } da. ham: { telegram }, { kod }, { key } ya da eski sayfanın oturumu için {}. */
export async function girisYap(request, env, ham) {
  const kurucu = async () => (env.KURUCU_KEYI === "iste" && !(await kurucuAcik(env)) ? { mesaj: "Önce Telegram'da bota key'ini gir, sonra site açılır." } : { kurucu: true });
  if (ham.key) {
    const { k, mesaj, ne, onemli } = await siteyeKeyle(env, ham.key);
    return k ? { k } : { mesaj, deneme: { kisi: await siteZiyaretcisi(request, env), ne, onemli } };
  }
  if (!ham.telegram && !ham.kod) return (await oturumOku(request, env)) || { mesaj: "Giriş geçersiz veya süresi dolmuş." };
  const uye = ham.telegram ? await telegramKullanicisi(env, ham.telegram) : null;
  const kisi = uye?.id ? String(uye.id) : await koduKullan(env, ham.kod);
  if (kisi === null) return { mesaj: ham.kod ? "Bu giriş bağlantısı kullanılmış ya da süresi dolmuş. Bottan yenisini iste." : "Giriş geçersiz veya süresi dolmuş." };
  if (kisi === "kurucu" || kisi === String(env.TELEGRAM_USER_ID)) return kurucu();
  const k = await kisininAcikKeyi(env, kisi);
  return k ? { k } : { mesaj: "Açık bir key'in yok. Önce Telegram'da bota key'ini gir.", ...(uye ? { deneme: { kisi: kisiKaydi(uye).kisi, ne: "Siteyi key'siz açmak istedi" } } : {}) };
}

// ───────── Sayfa ve dosyalar ─────────
const bos = (status, ek = {}) => new Response(null, { status, headers: { "Cache-Control": "no-store", ...GUVENLIK, ...ek } });

async function dosya(env, url, request, ek) {
  if (!env.ASSETS) return bos(503);
  const y = await env.ASSETS.fetch(new Request(url, { method: request.method, headers: request.headers }));
  const r = new Response(y.body, y);
  for (const [ad, deger] of Object.entries({ "Cache-Control": "private, no-cache", "Content-Security-Policy": SITE_CSP, ...GUVENLIK, ...ek })) r.headers.set(ad, deger);
  return r;
}

/** /site altındaki her dosya buradan geçer (wrangler.toml run_worker_first). */
export async function siteDosyasi(request, env) {
  const url = new URL(request.url), yol = url.pathname;
  if (!["GET", "HEAD"].includes(request.method)) return bos(405);
  if (yol === "/site") return bos(302, { Location: "/site/" });
  const [, resim] = yol.match(ORNEK_RESIM) || [];
  if (resim && url.searchParams.get("i") === (await resimImzasi(env, resim))) return dosya(env, url, request, { "Cache-Control": "public, max-age=86400" });
  const sayfa = yol === "/site/";
  let kim;
  try {
    kim = await oturumOku(request, env);
  } catch {
    return sayfa ? kapi("Şu an bakamıyorum, birazdan yeniden dene.", 503) : bos(503);
  }
  if (!kim) return sayfa ? kapi() : bos(404);
  if (!sayfa) return kim.kurucu || KISI_DOSYALARI.test(yol) ? dosya(env, url, request) : bos(404);
  return dosya(env, kim.kurucu ? url : new URL("/site/kisi/", url), request, { "Cache-Control": "no-store", Vary: "Cookie", ...cerez(kim.jeton) });
}

/** Key'i olmayanın gördüğü tek sayfa. Neyin kapısı olduğunu söylemez, hiçbir dosyaya bağlanmaz. */
function kapi(not = "", status = 200) {
  const no = hex(crypto.getRandomValues(new Uint8Array(16)));
  return new Response(KAPI.replaceAll("{no}", no).replace("{not}", not), {
    status,
    headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", Vary: "Cookie", ...GUVENLIK, "Content-Security-Policy": `default-src 'none'; script-src 'nonce-${no}'; style-src 'nonce-${no}'; img-src data:; connect-src 'self'; ${CERCEVE}` },
  });
}

const KAPI = `<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#080706">
<title>Giriş</title>
<link rel="icon" href="data:,">
<style nonce="{no}">
:root{color-scheme:dark}
*{box-sizing:border-box;margin:0}
[hidden]{display:none!important}
body{min-height:100svh;display:grid;place-content:center;padding:24px;background:#080706;color:#f6ead6;font:400 18px/1.5 system-ui,sans-serif}
main{width:min(420px,calc(100vw - 48px))}
h1{font-size:32px;line-height:1.15;font-weight:700;text-wrap:balance;margin-bottom:28px}
label{display:block;margin-bottom:8px;color:#b3a797}
input,button{font:inherit;width:100%;min-height:54px;border-radius:5px;border:1px solid rgba(246,234,214,.3)}
input{padding:0 14px;background:#14110e;color:inherit;font-family:ui-monospace,monospace;font-size:16px}
button{margin-top:12px;background:#f6ead6;color:#14100b;font-weight:600;cursor:pointer}
button[disabled]{opacity:.5;cursor:default}
:focus-visible{outline:2px solid #ffb14a;outline-offset:3px}
#mesaj{margin-top:16px;min-height:3em;color:#ff9a8a}
#bekle{color:#b3a797;text-align:center}
</style>
</head>
<body>
<main>
<p id="bekle" role="status">Açılıyor…</p>
<form id="kutu" hidden>
<h1>Bu sayfa key'le açılır.</h1>
<label for="key">Key'in</label>
<input id="key" autocomplete="off" autocapitalize="characters" autocorrect="off" spellcheck="false" enterkeyhint="go" maxlength="80" required>
<button id="gir">Gir</button>
<p id="mesaj" role="alert"></p>
</form>
<noscript>Giriş için tarayıcında JavaScript açık olmalı.</noscript>
</main>
<script nonce="{no}">
const NOT = "{not}";
const $ = (id) => document.getElementById(id);
async function iste(veri, baslik) {
  try {
    const r = await fetch("/site/api/giris", { method: "POST", headers: { "Content-Type": "application/json", ...baslik }, body: JSON.stringify(veri) });
    return { durum: r.status, ...(await r.json()) };
  } catch {
    return { mesaj: "Bağlantı kurulamadı. İnternetini kontrol et." };
  }
}
function goster(mesaj) {
  $("bekle").hidden = true;
  $("kutu").hidden = false;
  $("mesaj").textContent = mesaj || "";
  $("gir").disabled = false;
}
// Kapı kapanınca aynı adres içerinin sayfasını verir. Yeniden buraya düşülürse tarayıcı çerezi saklamıyordur.
function gec() {
  history.replaceState({ kapi: Date.now() }, "");
  location.reload();
}
async function basla() {
  const donus = Date.now() - (history.state?.kapi || 0) < 20000;
  history.replaceState(null, "");
  if (NOT) return goster(NOT);
  if (donus) return goster("Tarayıcın girişi saklamıyor. Çerezlere izin ver ya da sayfayı Telegram uygulamasından aç.");
  const bilgi = new URLSearchParams(location.hash.slice(1));
  const telegram = bilgi.get("tgWebAppData"), kod = bilgi.get("giris");
  if (kod) history.replaceState(null, "", location.pathname); // giriş kodu adreste ve geçmişte kalmasın
  if (telegram || kod) {
    const r = await iste(telegram ? { telegram } : { kod });
    return r.ok ? gec() : goster(r.mesaj);
  }
  let eski = "";
  try { eski = localStorage.getItem("oturum") || ""; } catch {}
  if (!eski) return goster();
  const r = await iste({}, { Authorization: "Bearer " + eski });
  if (r.ok || r.durum === 401) localStorage.removeItem("oturum");
  r.ok ? gec() : goster(r.durum === 401 ? "" : r.mesaj);
}
$("kutu").addEventListener("submit", async (olay) => {
  olay.preventDefault();
  $("gir").disabled = true;
  $("mesaj").textContent = "";
  const r = await iste({ key: $("key").value });
  if (r.ok) return gec();
  goster(r.mesaj);
  $("key").focus();
});
addEventListener("hashchange", basla);
basla();
</script>
</body>
</html>`;
