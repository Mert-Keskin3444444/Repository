/**
 * YouTube oturumu ve anahtarlar: bozulanı Mert Telegram'dan kendisi yeniler; bilgisayar, Cloudflare ya da kod gerekmez.
 *
 * Yenisi KV'de şifreli durur ("anahtarlar", AES-GCM; şifrenin anahtarı bot jetonundan türetilir) ve Worker'ın sırrının yerine geçer.
 * Sır sonradan Cloudflare'de değiştirilirse kayıt bırakılır: en son yenilenen geçerlidir.
 */
import { ANA, ciz, dugme, e, hataYazisi, kanalOku, kisa } from "./panel.js";
import { GROQ } from "./model.js";
import { podListesi, v2Yetkisi } from "./runpod.js";
import { sessizYukle } from "./sessiz.js";
import { ekKanal } from "./sosyal.js";
import { anaKanalYaz } from "./sosyal_platform.js";

const KAYIT = "anahtarlar";
const ESKI_ANAHTAR_MS = 12 * 3600000; // açık podun taşıdığı eski RunPod anahtarı bu kadar daha geçer
const BELLEK_MS = 60000;
const IZIN_SN = 3600;
const YT_IZNI = "https://www.googleapis.com/auth/youtube.force-ssl"; // yükleme, kapak, altyazı, yorum ve sayılar: hepsi bu tek izinle olur
const RAPOR_IZNI = "https://www.googleapis.com/auth/yt-analytics.readonly"; // izlenme süresi raporu (video koçu)
const IZINLER = [YT_IZNI, "https://www.googleapis.com/auth/youtube.readonly", RAPOR_IZNI].join(" ");
const YT_JETON = "https://oauth2.googleapis.com/token";
// Google izni yalnız istemcide kayıtlı adrese yollar. İlki "Masaüstü uygulaması" istemcisinde kayıtsız da geçer, ikincisi web istemcisinde.
const GERI = ["http://127.0.0.1:8765/", "https://developers.google.com/oauthplayground"];
const YAYINLA = "https://console.cloud.google.com/auth/audience";

const ANAHTARLAR = {
  groq: {
    ad: "Groq (senaryo, sohbet, sesli mesaj)",
    sir: "GROQ_API_KEY",
    desen: /^gsk_\w{20,}$/,
    adres: "https://console.groq.com/keys",
    yol: ['Groq\'a gir, "Create API Key"e bas, bir ad ver.', "Çıkan <code>gsk_</code> ile başlayan anahtarı kopyala ve buraya gönder."],
    dene: async (env) => {
      const r = await fetch(`${GROQ}/models`, { signal: AbortSignal.timeout(9000), headers: { Authorization: `Bearer ${env.GROQ_API_KEY}` } });
      if (!r.ok) throw new Error(`Groq anahtarı kabul etmedi (HTTP ${r.status})`);
      return "";
    },
  },
  runpod: {
    ad: "RunPod (pod açma ve kapatma)",
    sir: "RUNPOD_API_KEY",
    desen: /^rpa_\w{20,}$/,
    adres: "https://www.runpod.io/console/user/settings",
    yol: ['RunPod\'da "API Keys" bölümünü aç, "Create API Key"e bas, yetki olarak "All" seç.', "Çıkan <code>rpa_</code> ile başlayan anahtarı kopyala ve buraya gönder."],
    dene: async (env) => {
      const acik = (await podListesi(env)).pods.filter((p) => p.desiredStatus === "RUNNING");
      if ((await v2Yetkisi(env)) === "kapali") throw new Error('bu anahtar pod açamıyor, "All" yetkisiyle yeni bir anahtar oluştur');
      return acik.length ? "⚠️ Şu an açık olan pod eski anahtarla çalışıyor. İşini bitirir ve haber verir; eski anahtarı RunPod'da sildiysen kendini kapatamaz, onu ben kapatırım." : "";
    },
  },
  github: {
    ad: "GitHub (botun kendi kodunu onarması)",
    sir: "GITHUB_TOKEN",
    desen: /^(?:github_pat_|ghp_)\w{20,}$/,
    adres: "https://github.com/settings/personal-access-tokens/new",
    yol: [
      'Süreyi en uzuna al, "Only select repositories" deyip <b>Repository</b> deposunu seç.',
      '"Repository permissions" altında Contents ve Pull requests için "Read and write", Actions için "Read-only" ver.',
      "Çıkan <code>github_pat_</code> ile başlayan jetonu kopyala ve buraya gönder.",
    ],
    dene: async (env, o) => {
      const r = await fetch(`https://api.github.com/repos/${o.a.GITHUB_REPO}`, { signal: AbortSignal.timeout(9000), headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, "User-Agent": "MertEngineBot" } });
      if (!r.ok) throw new Error(`GitHub jetonu kabul etmedi (HTTP ${r.status})`);
      if (!(await r.json()).permissions?.push) throw new Error("jetonun depoya yazma yetkisi yok");
      return "";
    },
  },
};

/** Anahtarın nasıl alınacağı, ekran görüntüsü yardımı için. */
export const anahtarAdimlari = (ad) => ANAHTARLAR[ad].yol;

const bayt = (metin) => new TextEncoder().encode(metin);
const b64 = (b) => btoa(String.fromCharCode(...new Uint8Array(b)));
const b64url = (b) => b64(b).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const coz64 = (x) => Uint8Array.from(atob(x), (c) => c.charCodeAt(0));
const ozet = (metin) => crypto.subtle.digest("SHA-256", bayt(metin));
// Site isteğinde env'in jetonu ekranı siteye yollayan işlevdir: anahtar hep asıl jetondan türetilir.
const sifreAnahtari = async (env) => crypto.subtle.importKey("raw", await ozet(`mert-anahtar-v1:${(env.HAM_ENV || env).TELEGRAM_BOT_TOKEN}`), "AES-GCM", false, ["encrypt", "decrypt"]);
/** Gizli metni KV'ye yazılacak hâle getirir. */
export async function sifrele(env, metin) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  return `${b64(iv)}.${b64(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, await sifreAnahtari(env), bayt(metin)))}`;
}
/** sifrele'nin tersi; bozuksa ya da bot jetonu değiştiyse null. */
export async function coz(env, kayit) {
  try {
    const [iv, veri] = String(kayit).split(".").map(coz64);
    return new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv }, await sifreAnahtari(env), veri));
  } catch {
    return null;
  }
}
const iz = async (sir) => b64(await ozet(`iz:${sir || ""}`)).slice(0, 12);

const istekAnahtari = (istek) => istek.headers.get("x-mert-key") || "";
/** İstek üretim podundan mı? RunPod anahtarı pod açıkken yenilendiyse podun taşıdığı eskisi de geçer, yoksa biten videonun haberi ve kopyası kaybolur. */
export const podMu = (env, istek) => Boolean(env.RUNPOD_API_KEY) && [env.RUNPOD_API_KEY, env.POD_ESKI_ANAHTAR].filter(Boolean).includes(istekAnahtari(istek));
/**
 * Bottan yeniden bağlanan YouTube oturumu: açık pod onu kuyrukla birlikte alır, açılırken aldığı eskisiyle yüklemez.
 * Eski RunPod anahtarıyla verilmez: anahtar sızdığı için yenilenmiş olabilir.
 */
export const podunJetonu = (env, istek) =>
  istekAnahtari(istek) === env.RUNPOD_API_KEY && env.HAM_ENV && env.YOUTUBE_REFRESH_TOKEN !== env.HAM_ENV.YOUTUBE_REFRESH_TOKEN ? env.YOUTUBE_REFRESH_TOKEN : undefined;

const bellek = new WeakMap(); // KV → { ts, degerler }: her istekte yeniden okunup çözülmesin

async function kayitCoz(env) {
  const kayit = (await env.CHAT_MEMORY.get(KAYIT, { type: "json" })) || {};
  const degerler = {};
  for (const [ad, k] of Object.entries(kayit)) {
    if (k.iz !== (await iz(env[ad]))) continue; // sır Cloudflare'de sonradan yenilenmiş
    const acik = await coz(env, k.v);
    if (acik) degerler[ad] = acik;
    if (acik && k.eski && Date.now() - k.ts < ESKI_ANAHTAR_MS) degerler.POD_ESKI_ANAHTAR = await coz(env, k.eski);
  }
  return degerler;
}

/** Telegram'dan yenilenen anahtarlar Worker'ın sırlarının yerine geçer. Podun taşıdığı biri yenilendiyse durmuş pod sürdürülmez: içinde eskisi durur. */
export async function anahtarliEnv(ham, env) {
  if (!ham.CHAT_MEMORY) return env;
  let b = bellek.get(ham.CHAT_MEMORY);
  if (!b || Date.now() - b.ts > BELLEK_MS) {
    const [degerler] = await Promise.all([kayitCoz(ham).catch(() => b?.degerler || {}), sessizYukle(ham).catch(() => {})]);
    bellek.set(ham.CHAT_MEMORY, (b = { ts: Date.now(), degerler }));
  }
  return { ...env, ...b.degerler, HAM_ENV: ham, ESKI_POD_OLMAZ: Boolean(b.degerler.RUNPOD_API_KEY || b.degerler.YOUTUBE_REFRESH_TOKEN) };
}

/** podda: açık pod şu anki anahtarla çalışıyor, bir süre o da geçerli kalsın. */
async function sakla(env, ad, deger, podda = false) {
  const ham = env.HAM_ENV;
  const eski = podda ? env[ad] : undefined;
  const kayit = (await env.CHAT_MEMORY.get(KAYIT, { type: "json" })) || {};
  await env.CHAT_MEMORY.put(KAYIT, JSON.stringify({ ...kayit, [ad]: { v: await sifrele(env, deger), iz: await iz(ham[ad]), ts: Date.now(), ...(eski && { eski: await sifrele(env, eski) }) } }));
  // KV başka bölgede bir dakika eski kalabilir: burada yeni değer hemen geçerli olsun.
  bellek.set(ham.CHAT_MEMORY, { ts: Date.now(), degerler: { ...bellek.get(ham.CHAT_MEMORY)?.degerler, [ad]: deger, ...(ad === "RUNPOD_API_KEY" && { POD_ESKI_ANAHTAR: eski }) } });
  env[ad] = deger;
}

// ───────── YouTube oturumu ─────────
const jetonIste = (env, alanlar) =>
  fetch(YT_JETON, {
    method: "POST",
    signal: AbortSignal.timeout(6000),
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ client_id: env.YOUTUBE_CLIENT_ID, client_secret: env.YOUTUBE_CLIENT_SECRET, ...alanlar }),
  }).then((r) => r.json());
// Google deneme modundaki uygulamanın iznini 7 günde kapatır ve kalan süreyi saniye olarak yazar.
const bitisi = (d) => (d.refresh_token_expires_in ? Date.now() + d.refresh_token_expires_in * 1000 : null);

/** token: geçerli jeton ya da null. kapali: Google girişi kesin reddetti, yeniden bağlanmadan düzelmez (ağ hatası kapalı sayılmaz). biter: iznin son günü biliniyorsa zamanı. */
export async function ytOturum(env) {
  if (!env.YOUTUBE_CLIENT_ID || !env.YOUTUBE_CLIENT_SECRET || !env.YOUTUBE_REFRESH_TOKEN) return { token: null, kapali: true };
  const d = await jetonIste(env, { refresh_token: env.YOUTUBE_REFRESH_TOKEN, grant_type: "refresh_token" }).catch(() => ({}));
  if (d.access_token) return { token: d.access_token, kapali: false, biter: bitisi(d) };
  return { token: null, kapali: /^(?:invalid_grant|invalid_client|unauthorized_client|deleted_client)$/.test(d.error) };
}

const izinAdresi = (env, { geri, durum, soru }) =>
  `https://accounts.google.com/o/oauth2/v2/auth?${new URLSearchParams({
    client_id: env.YOUTUBE_CLIENT_ID, redirect_uri: geri, response_type: "code", scope: IZINLER, access_type: "offline", prompt: "consent", state: durum, code_challenge: soru, code_challenge_method: "S256",
  })}`;

/** Google'ın bu istemci için kabul ettiği dönüş adresi. Kabul etmediğinde giriş yerine hata sayfasına yollar. */
async function geriSec(env, istek) {
  for (const geri of GERI) {
    const r = await fetch(izinAdresi(env, { ...istek, geri }), { redirect: "manual", signal: AbortSignal.timeout(6000) }).catch(() => null);
    if (!r || !/\/signin\/oauth\/error/.test(r.headers.get("location") || "")) return geri;
  }
  return null;
}

const EK = ".ek"; // dönüş adresindeki "state"in sonunda: kaydın süresi dolsa da hangi akış olduğu bilinir

/** ek: asıl kanalın yerine geçmez, sosyal medya hesaplarına eklenir (sosyal.js ekKanal). */
export async function youtubeBagla(o, ek = false) {
  const { env } = o;
  if (!env.YOUTUBE_CLIENT_ID || !env.YOUTUBE_CLIENT_SECRET) return ciz(o, ["⚠️ Botun Google uygulaması tanımlı değil (YOUTUBE_CLIENT_ID ve YOUTUBE_CLIENT_SECRET). Kurulumu: video/yayin/KURULUM.md"], [[ANA]]);
  // Yarım kalan izin sürer: "bağla" bir daha yazılınca açık duran Google sayfası geçersiz kalmasın.
  let istek = await bekleyenIzin(env);
  if (!istek?.geri || istek.durum.endsWith(EK) !== ek) {
    const sir = b64url(crypto.getRandomValues(new Uint8Array(48)));
    istek = { sir, soru: b64url(await ozet(sir)), durum: b64url(crypto.getRandomValues(new Uint8Array(16))) + (ek ? EK : "") };
    istek.geri = await geriSec(env, istek);
  }
  if (!istek.geri) {
    return ciz(o, ["⚠️ <b>GOOGLE DÖNÜŞ ADRESİNİ KABUL ETMİYOR</b>", "", "Google Cloud'da botun istemcisini aç, \"Yetkilendirilmiş yönlendirme URI'leri\"ne şunu ekle, kaydet ve yeniden dene:", `<code>${GERI[1]}</code>`], [[{ text: "🔧 Google Cloud", url: "https://console.cloud.google.com/auth/clients" }], [dugme("🔄 Yeniden Dene", ek ? "/sosyal bagla youtube" : "/youtube_bagla"), ANA]]);
  }
  await env.CHAT_MEMORY.put("yt_izin", JSON.stringify({ ...istek, ts: Date.now() }), { expirationTtl: IZIN_SN });
  await ciz(
    o,
    [
      ek ? "▶️ <b>BAŞKA YOUTUBE KANALI EKLE</b>" : "🔑 <b>YOUTUBE'U BAĞLA</b>",
      "",
      `1. Aşağıdaki düğmeye bas, ${ek ? "ekleyeceğin kanalın" : "kanalının"} Google hesabını seç ve izin ver. Sayfa Telegram'ın içinde açılıp hata verirse menüsünden "Tarayıcıda aç" de.`,
      "2. \"Google bu uygulamayı doğrulamadı\" yazarsa \"Gelişmiş\"e, sonra \"git\" yazan bağlantıya bas. Uygulama senin. Kutular çıkarsa hepsini işaretle.",
      `3. ${sonAdim(istek)}`,
      "",
      "<i>Bağlantı bir saat geçerli.</i>",
    ],
    [[{ text: "🔑 Google'da İzin Ver", url: izinAdresi(env, istek) }], [ANA]]
  );
}

const sonAdim = ({ geri }) =>
  geri === GERI[0]
    ? "Sonunda <b>açılmayan bir sayfa</b> gelir, bu doğru. Adres çubuğundaki adresin tamamını (127.0.0.1 ile başlar) kopyala ve buraya gönder."
    : "Sonunda Google'ın bir sayfası açılır, orada hiçbir düğmeye basma. Adres çubuğundaki adresin tamamını kopyala ve buraya gönder.";
/** Google'a yollanmış, dönüş adresi henüz gelmemiş izin; yoksa null. */
export const bekleyenIzin = (env) => env.CHAT_MEMORY.get("yt_izin", { type: "json" });

/** "Oldu mu", "YouTube bağlı mı": bağlıysa kanalını, yarım kaldıysa kalan adımı söyler, hiç başlamadıysa bağlamayı başlatır. */
async function youtubeDurumu(o) {
  const [{ token, kapali, biter }, istek] = await Promise.all([ytOturum(o.env), bekleyenIzin(o.env)]);
  const kanal = token && (await kanalOku(o, token).catch(() => null));
  const ek = Boolean(istek?.durum.endsWith(EK));
  const yarim = istek?.geri && (ek || !token);
  if (!token && kapali && !yarim) return youtubeBagla(o);
  await ciz(
    o,
    [
      token ? "✅ <b>YOUTUBE BAĞLI</b>" : kapali ? "⏳ <b>YOUTUBE HENÜZ BAĞLANMADI</b>" : "🟡 <b>YOUTUBE ŞU AN YANIT VERMİYOR</b>",
      token ? (kanal ? `📺 Kanal: <b>${e(kisa(kanal.ad, 60))}</b>. Videolar bu kanala yüklenir.` : "Oturum açık, videolar kanalına yüklenir.") : kapali ? null : "Bağlantı kopmuş görünmüyor, birazdan yeniden sor.",
      biter ? `⏳ Google bu izni ${Math.max(1, Math.round((biter - Date.now()) / 86400000))} gün sonra kapatır, o zaman yeniden bağlarsın.` : null,
      yarim ? `${token ? "\nEkleyeceğin öteki kanal henüz bağlanmadı. " : ""}Google'da izin verdiysen tek adım kaldı.\n\n👉 ${sonAdim(istek)}\n\nİzin vermediysen önce aşağıdaki düğmeye bas.` : null,
    ],
    [yarim ? [{ text: "🔑 Google'da İzin Ver", url: izinAdresi(o.env, istek) }] : null, [ANA]]
  );
}

async function izinGeldi(o, metin) {
  const { env } = o;
  const adres = donusAdresi(metin);
  if (!adres) return ciz(o, ["⚠️ <b>ADRES EKSİK GELDİ</b>", "Açılmayan sayfada adres çubuğuna dokun, <b>Tümünü Seç</b> ve <b>Kopyala</b> de, sonra buraya yapıştır. İçinde <code>code=</code> geçen uzun bir adres olmalı."], [[dugme("🔑 YouTube'u Bağla", "/youtube_bagla"), ANA]]);
  const q = new URL(adres).searchParams;
  const ek = String(q.get("state")).endsWith(EK);
  const olmadi = (neden) => ciz(o, ["⚠️ <b>YOUTUBE BAĞLANMADI</b>", neden], [[dugme("🔄 Baştan Başla", ek ? "/sosyal bagla youtube" : "/youtube_bagla"), ANA]]);
  const istek = await bekleyenIzin(env);
  if (!istek || istek.durum !== q.get("state")) return olmadi("Bu adres eski bir denemeden kalmış ya da süresi dolmuş.");
  if (!q.get("code")) return olmadi("Google'da izin verilmemiş.");
  await env.CHAT_MEMORY.delete("yt_izin"); // kod tek kullanımlıktır
  const d = await jetonIste(env, { code: q.get("code"), code_verifier: istek.sir, redirect_uri: istek.geri, grant_type: "authorization_code" }).catch((h) => ({ error: hataYazisi(h) }));
  if (!d.refresh_token || !d.access_token) return olmadi(`Google izni tamamlamadı (${e(kisa(d.error?.message || d.error || "yanıt eksik", 80))}).`);
  if (d.scope && !d.scope.includes(YT_IZNI)) return olmadi("İzin sayfasındaki YouTube kutusu işaretlenmemiş. Baştan başla ve kutuların hepsini işaretle.");
  const kanal = await kanalOku(o, d.access_token);
  if (!kanal) return olmadi("Bu Google hesabında YouTube kanalı görünmüyor. Baştan başla ve kanalının hesabını seç.");
  const gun = d.refresh_token_expires_in && Math.round(d.refresh_token_expires_in / 86400);
  if (ek) return ekKanal(o, { jeton: d.refresh_token, kanal, omur: gun });
  await sakla(env, "YOUTUBE_REFRESH_TOKEN", d.refresh_token);
  await anaKanalYaz(env, kanal);
  await ciz(
    o,
    [
      "✅ <b>YOUTUBE BAĞLANDI</b>",
      `📺 Kanal: <b>${e(kisa(kanal.ad, 60))}</b>. Videolar bundan sonra bu kanala yüklenir.`,
      d.scope && !d.scope.includes(RAPOR_IZNI) ? "ℹ️ İzlenme raporu iznini vermedin: videolar yine yüklenir, yalnız izlenme süresi okunamaz." : null,
      ...(gun ? ["", `⏳ Google bu izni ${gun} gün sonra kapatır, çünkü uygulaman deneme modunda. Kalıcı olması için Google Cloud'da "Uygulamayı yayınla"ya bas, sonra bir kez daha bağla.`] : []),
    ],
    [gun ? [{ text: "📢 Uygulamayı Yayınla", url: YAYINLA }] : null, [dugme("🔁 Başka Kanal Bağla", "+/youtube_bagla"), dugme("🎥 Son Üretimler", "+/gecmis")], [ANA]]
  );
}

// ───────── Ekranlar ve yanıtlar ─────────
const anahtarOku = (metin) => Object.values(ANAHTARLAR).find((x) => x.desen.test(metin));
// Safari adresi "http://" olmadan da kopyalar, Mert yanına söz de yazabilir.
const donusAdresi = (metin) => {
  const adres = String(metin).match(/(?:https?:\/\/)?(?:127\.0\.0\.1:8765|developers\.google\.com\/oauthplayground)\/?\?\S+/)?.[0];
  return adres && /[?&]state=/.test(adres) && /[?&](?:code|error)=/.test(adres) ? adres.replace(/^(?!https?:)/, "http://") : null;
};
const izinMi = (metin) => Boolean(donusAdresi(metin)) || /(?<!\d)127\.0\.0\.1(?!\d)/.test(metin); // yarım kopyalanan adres de sohbet değildir

/** Bota yapıştırılan anahtar ya da Google'ın izin adresi mi? */
export const anahtarMi = (metin) => Boolean(anahtarOku(metin)) || izinMi(metin);
/** Yazara (Durable Object kaydına) verilmeyecek mesaj: anahtarın kendisi (buf_: Buffer) ya da "🔑" ile başlayan bir isteme yanıt. */
export const gizliMi = (metin, istem) => anahtarMi(metin) || /^\s*buf_/.test(metin) || String(istem || "").startsWith("🔑");

export async function anahtarYaniti(o, metin, mesajNo) {
  const { env } = o;
  if (izinMi(metin)) return izinGeldi(o, metin);
  const x = anahtarOku(metin);
  // Anahtar sohbet geçmişinde durmasın.
  const silindi = (await o.a.tgCall(env.TELEGRAM_BOT_TOKEN, "deleteMessage", { chat_id: o.chatId, message_id: mesajNo }))?.ok;
  const uyari = silindi ? null : "🧹 Mesajını silemedim, içinde anahtar olduğu için sen sil.";
  try {
    const not = await x.dene({ ...env, [x.sir]: metin }, o);
    await sakla(env, x.sir, metin, x === ANAHTARLAR.runpod && Boolean(not));
    await ciz(o, ["✅ <b>ANAHTAR YENİLENDİ</b>", `${x.ad} artık yeni anahtarla çalışıyor.`, not || null, uyari], [[dugme("🩺 Sistem", "+/sistem"), ANA]]);
  } catch (h) {
    await ciz(o, ["⚠️ <b>ANAHTAR DEĞİŞMEDİ</b>", `${x.ad}: ${e(kisa(hataYazisi(h), 120))}. Eskisi duruyor.`, uyari], [[dugme("🔑 Anahtarlar", "+/anahtarlar"), ANA]]);
  }
}

export async function anahtarKomutu(cmd, parts, o) {
  const x = cmd === "/anahtarlar" && ANAHTARLAR[parts[1]];
  if (cmd === "/youtube_bagla") await (parts[1] === "durum" ? youtubeDurumu(o) : youtubeBagla(o));
  else if (x) await ciz(o, [`🔑 <b>${x.ad}</b>`, "", ...x.yol.map((s, i) => `${i + 1}. ${s}`), "", "<i>Anahtarı denerim, çalışıyorsa şifreleyip saklarım ve mesajını silerim.</i>"], [[{ text: "🌐 Siteyi Aç", url: x.adres }], [dugme("⬅ Anahtarlar", "/anahtarlar"), ANA]]);
  else if (cmd === "/anahtarlar") await ciz(o, ["🔑 <b>ANAHTARLAR</b>", "", "Bir bağlantı koparsa buradan yenilersin. Hangisinin bozuk olduğunu Sistem ekranı söyler, kopunca ben de haber veririm."], [[dugme("📺 YouTube'u Bağla", "/youtube_bagla")], [dugme("🧠 Groq", "/anahtarlar groq"), dugme("🖥 RunPod", "/anahtarlar runpod"), dugme("🐙 GitHub", "/anahtarlar github")], [dugme("🩺 Sistem", "/sistem"), ANA]]);
  else return false;
  return true;
}
