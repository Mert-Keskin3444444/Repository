/**
 * Web sitesi (/site/): Telegram panelinin tarayıcıdaki eşi. Sayfa dosyaları public/site içindedir; bu dosya yalnız
 * giriş ve veri uçlarıdır. İş mantığı burada tekrarlanmaz: düğmeler Telegram'daki komutların aynısını çalıştırır,
 * bot anahtarı yerine verilen yakalayıcı mesajı sohbete değil siteye döndürür (bkz. tgCall).
 *
 * Giriş: Telegram içinden açılınca Telegram'ın imzası, tarayıcıda /site komutunun verdiği tek kullanımlık bağlantı.
 * Adres herkese açıktır: girişsiz hiçbir uç veri vermez, hiçbir komut çalışmaz.
 */
import { VIDEO_AYAR, acikAyarlar } from "./ayar.js";
import { diziBaslat, dizileriOku, diziSurdur, diziYaniti, yasayanBolumler } from "./dizi.js";
import { acikSecimler, kazanan, oySay, secimBaslat } from "./etkilesim.js";
import { bolumler as filmBolumleri, yenisiVar } from "./film.js";
import { gundemOku, trendFikirleri } from "./trend.js";
import { ALANLAR, ayarlar, basariliMi, birlesikHarf, duzenlemeYaniti, hataYazisi, hesap, kanalOku, kisa, nedeni, ortalama, sonVideolar, uretiyorMu, yuzde } from "./panel.js";

export const SITE_ADRESI = "https://mert-engine-telegram.itiraf814-ed1.workers.dev/site/";
const OTURUM_SN = 30 * 86400;
const BAGLANTI_SN = 600;
const TELEGRAM_IMZA_SN = 3600;

const KIMLIK = "[\\w-]{1,40}";
const VIDEO = "[\\w-]{11}";
const degerler = (alan) => Object.keys(VIDEO_AYAR[alan].degerler).join("|");
// Siteden çalışabilecek komutların tamamı. Listede olmayan (pod silme, kod değiştirme...) reddedilir.
const IZINLI = [
  `/is_tasi ${KIMLIK} (bas|yukari|asagi)`, `/is_kalite ${KIMLIK} (720p60|1080p60|4K60)`, `/uret_sil ${KIMLIK}`, "/uret_temizle evet",
  `/uret_yenile ${KIMLIK}`, "/uret_baslat", `/tekrar ${KIMLIK}`, `/devam ${KIMLIK}`, `/yukle_tekrar ${KIMLIK}`,
  `/kapat ${KIMLIK} evet`, "/hepsinikapat", "/link", "/sistem", "/yayin_mod (auto|manuel)", "/otofabrika (ac [135]|kapat)",
  `/yayinla ${VIDEO}`, `/yt_gizle ${VIDEO} evet`, `/zamanla ${VIDEO} (iptal|\\d{10})`,
  `/altyazi (${degerler("altyazi")})`, `/is_altyazi ${KIMLIK} (${degerler("altyazi")})`, `/is_anlatici ${KIMLIK} (${degerler("anlatici")})`,
  `/is_kurgu ${KIMLIK} (${degerler("kurgu")})`, ...acikAyarlar().map(([k]) => `/video_ayar ${k} (${degerler(k)})`),
  `/dizi_sil ${KIMLIK} evet`, `/secim_devam ${KIMLIK} [ab]`, `/film_sec ${KIMLIK} (7|14|30)`, "/film_kur (7|14|30)",
  "/(rapor_ayar|hatirlat) (9|12|18|21|kapat)", "/uyari (1|2|5|10|kapat)",
].map((k) => new RegExp(`^${k}$`));

const yanit = (veri, status = 200) => Response.json(veri, { status, headers: { "Cache-Control": "no-store" } });
const duz = (x) => String(x || "").replace(/<[^>]+>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").trim();
const adi = (x) => x.replace(/^[^\p{L}\d]+/u, ""); // baştaki emoji Telegram içindir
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
  const uretiyor = uretiyorMu(u) && (!h || h.uretim.length > 0); // pod kapandıysa son aşama artık geçerli değil
  return {
    uretim: uretiyor ? { id: u.id, baslik: u.baslik, asama: u.asama, ts: u.ts, yuzde: yuzde(u.asama) } : null,
    kuyruk: kuyruk.map((k) => ({
      id: k.id, baslik: k.baslik || kisa(k.konu, 90), konu: kisa(k.konu, 300), tarz: k.tarz || "", sure: k.sure || 15,
      res: k.cozunurluk || "720p60", yayin: k.yayin_turu || "short", hazir: Boolean(k.hazir_video),
      dizi: k.dizi ? { ad: k.dizi.ad, bolum: k.dizi.bolum } : null, secim: k.secim?.bolum || 0, film: k.bolumler?.length || 0, tahmin: ortalama(gecmis, k),
    })),
    gecmis,
    pod: h && {
      bakiye: h.bakiye,
      saatlik: h.saatlik,
      liste: h.pods.map((p) => ({
        id: p.id, ad: p.name, acik: p.desiredStatus === "RUNNING", uretim: h.uretim.includes(p), gpu: p.machine?.gpuDisplayName || "GPU", ucret: Number(p.costPerHr || 0),
        acikSn: Number(p.runtime?.uptimeInSeconds || 0), yuk: p.runtime?.gpus?.[0] ? Number(p.runtime.gpus[0].gpuUtilPercent || 0) : null,
      })),
    },
    ort: ortalama(gecmis),
    mod,
    fabrika: fabrika === "on" ? Number(kalan) || 0 : 0, // pod kapalıysa bu kadar video bekliyordur
    plan,
    ayar,
    wiz: Object.fromEntries(acikAyarlar().map(([k]) => [k, wiz[k]])),
    secenek: Object.fromEntries(acikAyarlar().map(([k, t]) => [k, Object.entries(t.degerler).map(([id, x]) => ({ id: k === "sure" ? Number(id) : id, ad: adi(x.ad), ne: x.ne || "" }))])),
    tarzlar: Object.entries(a.TARZLAR).map(([id, t]) => ({ id, ad: adi(t.ad) })),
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

/** Diziler sayfası: aynı kahramanlı diziler, izleyici oylaması ve filme girebilecek bölümler. */
async function diziler(o, gun) {
  const { env, a } = o;
  const [liste, kuyruk, gecmis, acik, film] = await Promise.all([dizileriOku(o), a.kuyrukOku(env), a.kvGet(env, "uretim_gecmis", [], "json"), acikSecimler(o), filmBolumleri(o, gun)]);
  const kuyrukta = (d, b) => kuyruk.find((k) => k.id === b.id || (k.dizi?.id === d.id && k.dizi.bolum === b.no))?.id || "";
  const yayinda = acik.filter((x) => x.k?.durum === "yayinda").slice(-5); // her sayım YouTube'a ayrı istektir
  const token = yayinda.length ? await a.ytAccessToken(env) : null;
  const oylar = new Map(await Promise.all(yayinda.map(async ({ s, k }) => [s.id, token ? await oySay(token, k.videoId, s) : { A: 0, B: 0, hata: "YouTube bağlantısı yenilenemedi." }])));
  const secili = new Set(film.secili.map((k) => k.id));
  const sn = (k) => Number(k.sure) || 15;
  return {
    diziler: liste.reverse().map((d) => ({
      id: d.id, ad: d.ad, tarz: d.tarz, anlatici: d.anlatici || "", karakter: d.karakter || "",
      bolumler: yasayanBolumler(d, kuyruk, gecmis).map((b) => ({ no: b.no, id: b.id, baslik: b.baslik.replace(/ \| Bölüm \d+$/, ""), ozet: b.ozet || "", kuyrukta: kuyrukta(d, b) })),
    })),
    secimler: acik.reverse().map(({ s, k }) => {
      const oy = oylar.get(s.id) || null;
      return { id: s.id, bolum: s.bolum, baslik: s.baslik, fikir: s.fikir, a: s.a, b: s.b, videoId: k?.videoId || "", yayinda: k?.durum === "yayinda", oy, kazanan: oy ? kazanan(oy) : "" };
    }),
    film: {
      gun, sigmayan: film.sigmayan, sn: film.secili.reduce((t, k) => t + sn(k), 0), kuyrukta: kuyruk.find((k) => k.bolumler)?.id || "",
      bolumler: film.hepsi.map((k) => ({ id: k.id, baslik: k.baslik, sn: sn(k), secili: secili.has(k.id), eski: !secili.has(k.id) && yenisiVar(film.secili, k) })),
    },
  };
}

async function gundem(o) {
  const { kaynak, liste } = await gundemOku();
  if (!liste.length) return { ok: false, mesaj: "Gündem şu an okunamadı. Birazdan tekrar dene." };
  const fikirler = await trendFikirleri(o, liste);
  if (!fikirler.length) return { ok: false, mesaj: "Gündem okundu ama uygun, özgün bir fikir çıkmadı. Birazdan tekrar dene." };
  return { ok: true, kaynak, fikirler: fikirler.map((f) => ({ fikir: f.fikir, tarz: f.tarz, gundem: f.gundem, bag: f.bag })) };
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
  const ok = basariliMi(mesaj);
  return { ok, mesaj: ok ? mesaj : nedeni(mesaj) };
};

async function komut(o, metin) {
  if (!IZINLI.some((k) => k.test(metin))) return { ok: false, mesaj: "Bu işlem siteden yapılamaz." };
  const y = yakalayan(o);
  await o.a.dugmeCalistir(metin, y.o.env, o.chatId, 1);
  // Bu ikisi liste ekranıyla döner; listedeki bir video adı ("... bulunamadı") hata sanılmasın.
  const liste = y.mesajlar.at(-1);
  if (/^\/(film_sec|dizi_sil) /.test(metin) && /^(🎞|📺)/u.test(liste)) return { ok: true, mesaj: liste };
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

async function diziAdi(o, { id, metin }) {
  if (!new RegExp(`^${KIMLIK}$`).test(id) || !String(metin || "").trim()) return { ok: false, mesaj: "Boş bırakılamaz." };
  const y = yakalayan(o);
  if (!(await diziYaniti(y.o, `📺 Dizi adı • #${id}\n`, String(metin).trim()))) return { ok: false, mesaj: "Ad / işaretiyle başlayamaz." };
  const s = sonuc(y.mesajlar);
  return { ok: s.ok, mesaj: s.mesaj.split("\n")[0] };
}

/** Yeni dizi, dizinin sıradaki bölümü (g.dizi) ya da izleyicinin seçtiği hikâye: Telegram'daki akışın aynısı. */
async function yeniBolum(o, g, konu) {
  const y = yakalayan(o);
  const eskiler = new Set((await o.a.kuyrukOku(o.env)).map((k) => k.id));
  if (g.tur === "secim") await secimBaslat(y.o, konu);
  else if (g.dizi) await diziSurdur(y.o, String(g.dizi), konu);
  else await diziBaslat(y.o, konu);
  const yeni = (await o.a.kuyrukOku(o.env)).find((k) => !eskiler.has(k.id) && (k.dizi || k.secim));
  if (!yeni) return { ok: false, mesaj: (y.mesajlar.at(-1) || "Bölüm yazılamadı.").split("\n")[0] };
  return { ok: true, id: yeni.id, mesaj: `${yeni.dizi ? `${yeni.dizi.ad}, ${yeni.dizi.bolum}. bölüm` : "İki yollu hikâye"} kuyruğa eklendi.`, kusurlar: yeni.kusurlar || [] };
}

async function yeniVideo(o, g) {
  const { env, a } = o;
  if ((await a.kuyrukOku(env)).length >= 30) return { ok: false, mesaj: "Kuyruk dolu (30 iş). Önce birkaçını üret veya sil." };
  const kayitli = await a.sihirbazAyar(env);
  let konu = String(g.konu || "").trim().slice(0, 1500);
  let tarz = Object.hasOwn(a.TARZLAR, g.tarz) ? g.tarz : "";
  let neden = "";
  const ayar = { ...kayitli };
  for (const [k, t] of acikAyarlar()) if (Object.hasOwn(t.degerler, String(g[k]))) ayar[k] = k === "sure" ? Number(g[k]) : g[k];
  ayar.sahne = Math.ceil(ayar.sure / 5);
  const bolum = ["dizi", "secim"].includes(g.tur);
  if (!g.rastgele && !g.dizi && !konu) return { ok: false, mesaj: "Önce konuyu yaz." };
  // Seçimler Telegram'daki sihirbazla ortaktır; yalnız değişen yazılır (KV'nin günlük yazma sınırı var).
  // Rastgele'de süreyi AI seçer, Mert'in kayıtlı süresi değişmez.
  for (const [k, t] of acikAyarlar()) if (ayar[k] !== kayitli[k] && !(k === "sure" && g.rastgele && !bolum)) await env.CHAT_MEMORY.put(t.kv, String(ayar[k]));
  // Kayıt KV'de bu istekte henüz görünmeyebilir: seçilen ayar doğrudan verilir.
  if (bolum) return yeniBolum({ ...o, a: { ...a, sihirbazAyar: async () => ayar } }, g, g.rastgele ? "" : konu);
  if (g.rastgele) {
    const karar = await a.ajansKarari(env, 8000, ayar.yayin);
    ({ fikir: konu, tarz, neden } = karar);
    Object.assign(ayar, { sure: karar.sure, yayin: karar.yayin, sahne: Math.ceil(karar.sure / 5) });
  }
  const paket = await a.uretimPaketi(env, konu, tarz, ayar);
  if (!paket) return { ok: false, mesaj: "Senaryo şu an tamamlanamadı, kuyruğa eklenmedi. Birazdan tekrar dene.", konu };
  const { is, sira } = await a.isEkle(env, konu, tarz, ayar, paket);
  if (!g.rastgele) await a.konuKaydet(env, konu).catch(() => {}); // Rastgele aynı konuyu bir daha önermesin
  return { ok: true, id: is.id, mesaj: `Kuyruğa eklendi, sıra ${sira}.`, neden, kusurlar: paket.kusurlar || [] };
}

/** /site/api isteklerini karşılar; başka yol için null döner. ortam: o'yu kuran işlev (panelOrtami). */
export async function siteIstegi(request, env, ortam) {
  const yol = new URL(request.url).pathname;
  if (request.method === "GET" && yol === "/") return Response.redirect(new URL("/site/", request.url).href, 302);
  if (!yol.startsWith("/site/api/")) return null;
  const uc = `${request.method} ${yol.slice(10)}`;
  const ham = request.method === "POST" ? (await request.json().catch(() => null)) || {} : {};
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_USER_ID) return yanit({ ok: false, mesaj: "Site ayarlı değil." }, 503);
  if (uc === "POST giris") {
    const gecerli = ham.telegram ? await telegramKullanicisi(env, ham.telegram) : await koduKullan(env, ham.kod);
    return gecerli ? yanit({ ok: true, oturum: await oturumAc(env) }) : yanit({ ok: false, mesaj: "Giriş geçersiz veya süresi dolmuş." }, 401);
  }
  if (!(await oturumGecerli(env, request))) return yanit({ ok: false, mesaj: "Giriş gerekli." }, 401);
  const o = ortam(env, env.TELEGRAM_USER_ID);
  const govde = JSON.parse(JSON.stringify(ham), birlesikHarf);
  const id = new URL(request.url).searchParams.get("id") || "";
  try {
    switch (uc) {
      case "GET durum":
        return yanit({ ok: true, ...(await durum(o)) });
      case "GET kanal":
        return yanit({ ok: true, ...(await kanal(o)) });
      case "GET diziler":
        return yanit({ ok: true, ...(await diziler(o, [7, 14, 30].includes(Number(id)) ? Number(id) : 7)) });
      case "GET gundem":
        return yanit(await gundem(o));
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
        return yanit(await (govde.alan === "dizi" ? diziAdi : duzenle)(o, govde));
      case "POST yeni":
        return yanit(await yeniVideo(o, govde));
    }
    return yanit({ ok: false, mesaj: "Böyle bir uç yok." }, 404);
  } catch (h) {
    return yanit({ ok: false, mesaj: hataYazisi(h).slice(0, 300) }, 500);
  }
}
