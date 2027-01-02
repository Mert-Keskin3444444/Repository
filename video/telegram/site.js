/**
 * Web sitesi (/site/): Telegram panelinin tarayıcıdaki eşi. Sayfa dosyaları public/site içindedir; bu dosya yalnız
 * giriş ve veri uçlarıdır. İş mantığı burada tekrarlanmaz: düğmeler Telegram'daki komutların aynısını çalıştırır,
 * bot anahtarı yerine verilen yakalayıcı mesajı sohbete değil siteye döndürür (bkz. tgCall).
 *
 * Kimin gireceğine site_kapisi.js bakar. Buradaki bütün uçlar kurucunundur; key'le giren yalnız kendi bölümünün uçlarına ulaşır (kisiUcu).
 */
import { VIDEO_AYAR, acikAyarlar } from "./ayar.js";
import { diziBaslat, dizileriOku, diziSurdur, diziYaniti, yasayanBolumler } from "./dizi.js";
import { acikSecimler, kazanan, oySay, secimBaslat } from "./etkilesim.js";
import { ISTEM as FIKIR_ISTEMI, fikirYaniti } from "./fikir.js";
import { bolumler as filmBolumleri, yenisiVar } from "./film.js";
import { KONU_ISTEMI, fotoYaniti } from "./foto.js";
import { tanitimYaniti } from "./tanitim.js";
import { planYaniti } from "./plan.js";
import { ilhamYaniti } from "./ilham.js";
import { takimYaniti } from "./takim.js";
import { vitrinYaniti } from "./vitrin.js";
import { imzaYaniti } from "./gorunum.js";
import { kapiAcik } from "./kalite_kapisi.js";
import { gizlilikSayfasi } from "./gizlilik.js";
import { deneyen, istekGonder, kisiBolumu } from "./keyler.js";
import { otopilotYaniti } from "./otopilot.js";
import { CIKIS, girisYap, oturumCerezi, oturumlariKapat, oturumOku, siteDosyasi } from "./site_kapisi.js";
import { hex, kurucuBaglantisi, SITE_ADRESI } from "./site_imza.js";
import { TAKVIM_SAATLERI, takvimSaatleri } from "./takvim.js";
import { telaffuzYaniti } from "./telaffuz.js";
import { gundemOku, trendFikirleri } from "./trend.js";
import { onizlemeCiz, onizlemeEngeli, onizlemeOku, onizlemeResmi, sahneIstegiUygula } from "./onizleme.js";
import { BEKLEME_SOZU, bekleyis } from "./pod_bekle.js";
import { KART_ADI } from "./runpod.js";
import { yorumYaniti } from "./yorum.js";
import { denemeDisi, ALANLAR, asamaYazisi, ayarlar, basariliMi, birlesikHarf, duzenlemeYaniti, hataYazisi, hesap, kanalOku, kisa, nedeni, ortalama, sonVideolar, uretimOku, uretiyorMu, yuzde } from "./panel.js";

export { kurucuBaglantisi, SITE_ADRESI };

const KIMLIK = "[\\w-]{1,40}";
const VIDEO = "[\\w-]{11}";
const degerler = (alan) => Object.keys(VIDEO_AYAR[alan].degerler).join("|");
// Siteden çalışabilecek komutların tamamı. Listede olmayan (pod silme, kod değiştirme...) reddedilir.
const IZINLI = [
  `/is_tasi ${KIMLIK} (bas|yukari|asagi)`, `/is_kalite ${KIMLIK} (720p60|1080p60|4K60)`, `/uret_sil ${KIMLIK}`, "/uret_temizle evet",
  `/uret_yenile ${KIMLIK}`, "/uret_baslat", "/uret_baslat birak", `/tekrar ${KIMLIK}`, `/devam ${KIMLIK}`, `/yukle_tekrar ${KIMLIK}`,
  `/kapat ${KIMLIK} evet`, "/hepsinikapat", "/link", "/sistem", "/yayin_mod (auto|manuel|takvim)", "/yayin_mod kapi (ac|kapat)", `/takvim (saat (${TAKVIM_SAATLERI.join("|")})|diz|bosalt)`, "/otofabrika (ac [135]|kapat)",
  `/yayinla ${VIDEO}`, `/yt_gizle ${VIDEO} evet`, `/zamanla ${VIDEO} (iptal|\\d{10})`,
  `/altyazi (${degerler("altyazi")})`, `/is_altyazi ${KIMLIK} (${degerler("altyazi")})`, `/is_anlatici ${KIMLIK} (${degerler("anlatici")})`,
  `/is_kurgu ${KIMLIK} (${degerler("kurgu")})`, ...acikAyarlar().map(([k]) => `/video_ayar ${k} (${degerler(k)})`),
  `/dizi_sil ${KIMLIK} evet`, `/secim_devam ${KIMLIK} [ab]`, `/film_sec ${KIMLIK} (7|14|30)`, "/film_kur (7|14|30)",
  "/(rapor_ayar|hatirlat) (9|12|18|21|kapat)", "/uyari (1|2|5|10|kapat)",
].map((k) => new RegExp(`^${k}$`));
// Araçlar sayfasında aynen açılan bot ekranları (public/site/app.js ARACLAR) ve onların düğmeleri. Bu liste de kapalıdır: ekranda görünse bile
// deseni burada olmayan komut çalışmaz. Dosya, anahtar ve hesap isteyen adımların düğmesi siteden Telegram'a götürür.
const YORUM = "[\\w.-]{1,60}";
const ARAC = [
  "/otopilot", "/otopilot (ac|kapat|secenek|yaz|mola|hatada|haber)", "/otopilot mod (saat|araliksiz)", "/otopilot saat ([01]\\d|2[0-3]):[0-5]\\d", "/otopilot gun [1-7]",
  "/otopilot (kota|gunluk|sinir|taban|sure) \\d{1,3}",
  "/fikir", "/fikir (yaz|geri)", "/fikir oto (ac|kapat)", "/fikir s \\d{1,2}", "/fikir (ac|uret|bas|sil|bir) [a-z\\d]{6,12}",
  "/gunler", "/gunler (ac|kapat)", "/gunler fikir [\\w-]{1,24}",
  "/ilham", "/ilham (yaz|bak|son|ac|kapat|cikar)", "/ilham sil UC[\\w-]{22}", "/ilham koy [a-z\\d]{6,12}\\.[0-4]",
  "/takim", "/takim (yaz|duzen)", "/takim hazir [a-z]{1,20}", "/takim (gec|ac|tarz|yenile|sil) [a-z\\d]{6,12}", "/takim (tarz|koy) [a-z\\d]{6,12} [a-z]{1,20}", "/otopilot takim", "/otopilot takim [a-z\\d]{3,12}",
  "/plan", "/plan (kur|ac|kapat)", "/plan (ac|baska|yaz|bos) \\d{4}-\\d\\d-\\d\\d", "/plan onay [a-z\\d]{6,12}",
  "/foto", "/foto video", `/foto (ac|ad|konu|sil|yap|al) ${KIMLIK}`, `/foto sil ${KIMLIK} evet`, `/foto yap ${KIMLIK} [a-z]{1,20}`,
  "/tanitim", `/tanitim (ac|yap|bilgi|sil) ${KIMLIK}`, `/tanitim sil ${KIMLIK} evet`, `/tanitim reklam ${KIMLIK} (evet|hayir)`,
  "/sesim", "/sesim kapat", "/telaffuz", "/telaffuz ekle", "/telaffuz sil \\d{1,2}", "/sesim (ses|ac) [a-z\\d]{1,12}", "/muzigim", "/muzigim kapat", "/muzigim (parca|ac) [a-z\\d]{1,12}", "/imza", "/imza (yaz|yok|varsayilan|abone (ac|kapat))", "/takvim", "/takvim ac",
  "/sosyal", "/sosyal (yenile|videolar|sonuc)", `/sosyal hesap ${KIMLIK}`, `/sosyal (ac|plan) ${KIMLIK} [01]`, `/sosyal dil ${KIMLIK} (tr|en|es|de)`, `/sosyal gun ${KIMLIK} [0-6]`,
  `/sosyal saat ${KIMLIK} \\d{1,2}`,
  "/ceviri", "/ceviri son", `/ceviri ${VIDEO}`, "/ceviri oto (ac|kapat)", "/listeler", "/listeler (ac|kapat)",
  "/vitrin", "/vitrin (oner|elle|geri|film)", "/vitrin film (yap|koy)", "/vitrin yaz [a-z\\d]{6,12}",
  "/rehber", "/yenilikler", "/yenilikler [1-5]", "/devir", "/devir (para|baglanti|sorun|yedek|key|yapma)", "/basliklar", `/basliklar (yaz|geri) ${VIDEO}`, `/basliklar sec ${VIDEO} [a-z\\d]{6,12}\\.[0-2]`,
  "/acilis", "/acilis yaz [\\w-]{4,24}", "/acilis sec [\\w-]{4,24} [a-z\\d]{6,12}\\.[0-2]", "/acilis (basta|duz) [\\w-]{4,24}",
  "/karne", "/karne (30|uygula|geri)", "/karne (haber|ogren) (ac|kapat)", "/kazanc", "/kazanc yenile", "/inceleme", "/inceleme (ogren|haber|sifirla)",
  "/yorumlar", "/yorum", "/yorum haber (ac|kapat)", `/yorum (ac|baska|fikir|gec|yaz) ${YORUM}`, `/yorum gonder ${YORUM} [\\w-]{1,20}`, "/yorum hepsi [\\w-]{1,20}",
  "/yorum konular", "/yorum goster (ac|kapat)", "/yorum konu (\\d|hepsi) [a-z\\d]{6,12}",
].map((k) => new RegExp(`^${k}$`));
const TELEGRAMDA = /^\/(?:youtube_bagla|(?:foto|tanitim) ekle|sesim (?:kaydet|sil|dinle|dene|ornek|ad)|muzigim (?:ekle|sil|dinle|ad)|sosyal (?:bagla|anahtar|kanal|kaldir|video)(?: |$))/;
const siteden = (metin) => [...IZINLI, ...ARAC].some((k) => k.test(metin));

const yanit = (veri, status = 200, ek = {}) => Response.json(veri, { status, headers: { "Cache-Control": "no-store", ...ek } });
const duz = (x) => String(x || "").replace(/<[^>]+>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").trim();
const adi = (x) => x.replace(/^[^\p{L}\d]+/u, ""); // baştaki emoji Telegram içindir

/** /site komutu: Telegram içinde açan düğme ve tarayıcı için giriş bağlantısı. */
export async function siteKomutu(cmd, parts, o) {
  if (cmd !== "/site" && !(cmd === "/start" && parts[1] === "site")) return false;
  const cik = parts[1] === "cik";
  if (cik) await oturumlariKapat(o.env);
  await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    text: `${cik ? "🚪 Açık olan bütün tarayıcılardan çıkış yaptım.\n\n" : ""}🌐 <b>MERT ENGINE SİTESİ</b>\nHer zaman açık, pod gerekmez. Yalnız kurucu girer.\n\nTarayıcı düğmesi seni şifresiz içeri alır ve oturumun açık kalır: bağlantı 10 dakika geçerli, bir kez kullanılır. Kimseyle paylaşma.`,
    parse_mode: "HTML",
    reply_markup: {
      inline_keyboard: [[{ text: "⚡ Telegram'da Aç", web_app: { url: SITE_ADRESI } }], [{ text: "🖥 Tarayıcıda Aç", url: await kurucuBaglantisi(o.env) }], [{ text: "🚪 Bütün Tarayıcılardan Çık", callback_data: "/site cik" }]],
    },
  });
  return true;
}

// ───────── Okuma ─────────
async function durum(o) {
  const { env, a } = o;
  const oku = (k, v) => a.kvGet(env, k, v, "json");
  const [h, u, kuyruk, gecmis, mod, fabrika, kalan, plan, ayar, wiz, gunluk, yazilan, fabrikaYazari, saatler, kapi, bekleyen] = await Promise.all([
    hesap(o), uretimOku(o), a.kuyrukOku(env), oku("uretim_gecmis", []), a.yayinModu(env), a.kvGet(env, "otofabrika_mode"),
    a.kvGet(env, "otofabrika_kalan", "0"), oku("yayin_plani", []), ayarlar(o), a.sihirbazAyar(env), oku("kanal_gunluk", []),
    yazimlar(o), a.yazarDurumu(env, "fabrika"), takvimSaatleri(o), kapiAcik(o), bekleyis(env, a.kvGet),
  ]);
  const uretiyor = uretiyorMu(u) && (!h || h.uretim.length > 0); // pod kapandıysa son aşama artık geçerli değil
  return {
    uretim: uretiyor ? { id: u.id, baslik: u.baslik, asama: asamaYazisi(u), ts: u.ts, yuzde: yuzde(u.asama) } : null,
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
        id: p.id, ad: p.name, acik: p.desiredStatus === "RUNNING", uretim: h.uretim.includes(p), baska: p.desiredStatus === "RUNNING" && !h.acik.includes(p), // başka projenin podu (runpod.js baskaProje)
        gpu: p.machine?.gpuDisplayName || "GPU", ucret: Number(p.costPerHr || 0),
        acikSn: Number(p.runtime?.uptimeInSeconds || 0), yuk: p.runtime?.gpus?.[0] ? Number(p.runtime.gpus[0].gpuUtilPercent || 0) : null,
      })),
    },
    podBekliyor: bekleyen && h && !h.uretim.length ? bekleyen.ts : 0, // boş kart bekleyişi (pod_bekle.js)
    kart: KART_ADI,
    denemeDisi: await denemeDisi(o, kuyruk, h), // açık pod deneme üretirken Mert'in bekleyen işi
    ort: ortalama(gecmis),
    mod,
    kapi, // Kalite Kapısı
    fabrika: fabrika === "on" ? Number(kalan) || 0 : 0, // pod kapalıysa bu kadar video bekliyordur
    fabrikaYaziyor: Boolean(fabrikaYazari.suruyor && fabrikaYazari.is.fabrika.ac), // bitince podu kendisi açar
    yazimlar: yazilan,
    plan,
    takvim: { saatler, secenek: TAKVIM_SAATLERI },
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
/** Telegram'a gidecek mesajları toplayan ortam. Okuma çağrıları (getWebhookInfo) gerçekten yapılır. ekranlar: sohbette kalacak mesajlar, sırasıyla. */
function yakalayan(o) {
  const mesajlar = [], ekranlar = new Map();
  let no = 1;
  const token = async (metod, veri) => {
    if (metod.startsWith("get")) return o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, metod, veri);
    if (veri?.text) mesajlar.push(duz(veri.text));
    const kimlik = metod === "sendMessage" ? ++no : Number(veri?.message_id) || 1;
    if (metod === "deleteMessage") ekranlar.delete(kimlik);
    else if (veri?.text && /^(?:send|edit)Message/.test(metod)) ekranlar.set(kimlik, veri);
    return { ok: true, result: { message_id: kimlik } };
  };
  return { mesajlar, ekranlar, o: { ...o, bot: o.env, env: { ...o.env, TELEGRAM_BOT_TOKEN: token }, messageId: 1 } };
}
const sonuc = (mesajlar) => {
  const mesaj = mesajlar.at(-1) || "";
  const ok = mesaj === BEKLEME_SOZU || basariliMi(mesaj); // üretim istendi, kart boşalınca başlayacak: hata değil
  return { ok, mesaj: ok ? mesaj : nedeni(mesaj) };
};

// Senaryo 3-7 dakika yazılır, sayfa bu kadar bekletilmez: iş yazara (SenaryoYazari) verilir, sonuç "durum"da görünür.
// Her yuva ayrı bir yazardır; aynı anda daha çok senaryo yazılırsa modellerin dakikalık hakkı hepsine yetmez.
const YUVALAR = ["site:0", "site:1", "site:2"];
const SONUC_MS = 3600000;
const yuvalar = (o) => Promise.all(YUVALAR.map(async (yuva) => ({ yuva, ...(await o.a.yazarDurumu(o.env, yuva)) })));
/** is.anahtar: aynı senaryo ikinci kez istenmesin. hemen: yazara ulaşılamazsa işi bu istekte, kısa sürede yapar. */
async function yazdir(o, is, hemen) {
  const hepsi = await yuvalar(o);
  if (hepsi.some((y) => y.suruyor && is.anahtar && y.is.site.anahtar === is.anahtar)) return { ok: false, mesaj: "Bu senaryo zaten yazılıyor, bitince haber veririm." };
  const bos = hepsi.filter((y) => !y.suruyor);
  if (!bos.length) return { ok: false, mesaj: `Aynı anda en çok ${YUVALAR.length} senaryo yazılıyor. Biri bitince yeniden dene.` };
  const site = { ...is, id: hex(crypto.getRandomValues(new Uint8Array(6))), ts: Date.now() };
  for (const { yuva } of bos) {
    const yanit = await o.a.yazaraVer(o.env, yuva, { site });
    if (yanit === "alindi") return { ok: true, yazim: site.id, mesaj: "Senaryo özenle yazılıyor, 3-7 dakika sürebilir. Bitince haber veririm, beklerken başka iş yapabilirsin." };
    if (!yanit) break;
  }
  return hemen();
}
/** Yazarın içinde çalışır; o.env.YAZIM_NOTU doludur. */
export async function siteYaz(o, is) {
  const r = await { yeni: yeniYaz, komut: komutYaz, istem: istemYaz, duzenle: duzenleYaz, onizle: onizleYaz, sahne: sahneYaz }[is.uc](o, is);
  return { ...r, id: r.id || is.is, mesaj: adi(r.mesaj.split("\n")[0]) }; // komut bütün kartı döndürür
}

/** Sayfanın göreceği yazımlar: sürenler ve son bir saatte bitenler. */
const yazimlar = async (o) =>
  (await yuvalar(o)).flatMap(({ suruyor, is, sonuc }) => [
    ...(sonuc && Date.now() - sonuc.ts < SONUC_MS ? [{ id: sonuc.yazim, sonuc }] : []),
    ...(suruyor && is?.site ? [{ id: is.site.id, ad: is.site.ad, is: is.site.is || "", ...(is.site.uc === "onizle" ? { cizim: true } : {}), ts: is.site.ts, dk: Math.floor((Date.now() - is.site.ts) / 60000) }] : []),
  ]);

async function komut(o, metin) {
  if (!IZINLI.some((k) => k.test(metin))) return { ok: false, mesaj: "Bu işlem siteden yapılamaz." };
  // Açık kalmış eski bir sekmede düğme hâlâ durabilir: başka projenin podu siteden hiç kapanmaz.
  const [, podId] = metin.match(/^\/kapat (\S+)/) || [], h = podId && (await hesap(o));
  if (h && h.pods.some((p) => p.id === podId && p.desiredStatus === "RUNNING" && !h.acik.includes(p))) return { ok: false, mesaj: "Bu pod başka bir projenin, siteden kapatılmaz." };
  return o.a.SENARYO_YAZAN.test(metin) ? komutYazdir(o, metin) : komutYaz(o, { metin });
}
async function komutYazdir(o, metin) {
  const [ad, ...ek] = metin.split(" ");
  const id = ek.find((x) => x !== "yap" && x !== "uret");
  const yeniden = ad === "/uret_yenile";
  const is = yeniden && (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === id);
  const adi = yeniden ? is?.baslik || "Yeniden yazılan senaryo" : { "/foto": "Kahramanının filmi", "/tanitim": "Ürününün tanıtımı", "/fikir": "Defterindeki fikir" }[ad] || "Hikâyenin devamı";
  return yazdir(o, { uc: "komut", metin, anahtar: `is:${id}`, is: yeniden ? id : "", ad: adi }, () => komutYaz(o, { metin }));
}

async function komutYaz(o, { metin }) {
  const y = yakalayan(o);
  // Yazarda aynı düğmenin ikinci dokunuşunu yazarın kendisi durdurur.
  if (o.env.YAZIM_NOTU) await o.a.runCommand(metin, y.o.env, o.chatId, 1);
  else await o.a.dugmeCalistir(metin, y.o.env, o.chatId, 1);
  // Bu ikisi liste ekranıyla döner; listedeki bir video adı ("... bulunamadı") hata sanılmasın.
  const liste = y.mesajlar.at(-1);
  if (/^\/(film_sec|dizi_sil) /.test(metin) && /^(🎞|📺)/u.test(liste)) return { ok: true, mesaj: liste };
  // Hiç yanıt yoksa çift basma kilidi devrededir: aynı işlem Telegram'dan ya da başka sekmeden sürüyor.
  return y.mesajlar.length ? sonuc(y.mesajlar) : { ok: false, mesaj: "Bu işlem zaten sürüyor, birazdan sonucu görünür." };
}

// ───────── Araçlar ─────────
const SIMGE = /^(?:\p{Extended_Pictographic}|[\u{1F3FB}-\u{1F3FF}\uFE0F\u200D⬅➡◀▶]|\s)+/u;
function tusu({ text, callback_data, url, style }) {
  const ad = text.replace(SIMGE, "") || text;
  if (url) return /^https:\/\//.test(url) ? { ad, url } : null;
  const komut = String(callback_data || "").replace(/^\+/, "");
  if (TELEGRAMDA.test(`${komut} `)) return { ad, telegram: true };
  return siteden(komut) ? { ad, komut, tur: style === "danger" ? "kirmizi" : style ? "ana" : /^(?:✅|🟢|🔘|☑)/u.test(text) ? "secili" : "" } : null;
}
/** Botun mesajı → sayfanın çizeceği ekran. Siteden çalışmayan düğme (ana ekran, geri) gönderilmez. istem: yazı bekleyen mesaj, yanıtla birlikte geri gelir. */
function ekranYap({ text, parse_mode, reply_markup: r }) {
  const html = parse_mode === "HTML" ? text : text.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  const [bas, baslik, bilgi] = html.match(/^[^\p{L}<]*<b>([^<]+)<\/b>(?:\s*•\s*([^\n]+))?\s*\n\s*/u) || [""]; // "✈️ <b>OTOPİLOT</b>  •  🟢 açık"
  return {
    baslik: duz(baslik),
    bilgi: duz(bilgi).replace(SIMGE, ""),
    metin: html.slice(bas.length).replace(/bu mesaja yanıt olarak( gönder)?/gi, (_, g) => (g ? "aşağıdan gönder" : "aşağıya")).replace(/Aynı mesaja şöyle yanıtla/g, "Şöyle yaz"),
    tuslar: (r?.inline_keyboard || []).map((s) => s.map(tusu).filter(Boolean)).filter((s) => s.length),
    ...(r?.force_reply ? { istem: duz(text), ornek: r.input_field_placeholder || "" } : {}),
  };
}
const ekranYaniti = (y) =>
  y.ekranlar.size ? { ok: true, ekranlar: [...y.ekranlar.values()].map(ekranYap) } : { ok: false, mesaj: "Bu işlem zaten sürüyor, birazdan sonucu görünür." };

/** Botun ekranını siteye getirir: komut bir ekranı açar ya da düğmesine basar; istem ile yazi, yazı bekleyen mesajı yanıtlar. */
async function ekran(o, { komut: metin, istem, yazi }) {
  if (istem) return istemYaniti(o, String(istem), String(yazi || "").trim());
  metin = String(metin || "").replace(/^\+/, "");
  if (!siteden(metin)) return { ok: false, mesaj: "Bu işlem siteden yapılamaz." };
  if (o.a.SENARYO_YAZAN.test(metin)) return komutYazdir(o, metin);
  // Dört dilin altyazısı dakikalar sürer: Telegram'daki gibi yazar yapar, sonucu da oraya yazar.
  if (o.a.CEVIRI_ISI.test(metin) && (await o.a.yazaraVer(o.env, metin, { message: { text: metin, from: { id: o.chatId }, chat: { id: o.chatId } } })))
    return { ok: true, mesaj: "Çeviri başladı, birkaç dakika sürer. Sonucu Telegram'a yazarım." };
  const y = yakalayan(o);
  await o.a.dugmeCalistir(metin, y.o.env, o.chatId, 1);
  return ekranYaniti(y);
}
async function istemYaniti(o, istem, yazi) {
  if (!yazi) return { ok: false, mesaj: "Boş bırakılamaz." };
  if (yazi.startsWith("/")) return { ok: false, mesaj: "Metin / işaretiyle başlayamaz." };
  // Kahramana yazılan hikâye senaryo olur: dakikalar sürer, yazara gider.
  if (istem.startsWith(KONU_ISTEMI)) return yazdir(o, { uc: "istem", istem, yazi, anahtar: `istem:${yazi}`, ad: "Kahramanının filmi" }, () => istemYaz(o, { istem, yazi }));
  const y = yakalayan(o);
  if (!(await yanitla(y.o, istem, yazi))) return { ok: false, mesaj: "Bu yazı siteden gönderilemez, Telegram'da yaz." };
  const r = ekranYaniti(y), x = r.ekranlar?.at(-1);
  if (x && !x.tuslar.length && !x.istem) x.istem = istem; // bot yazıyı anlamadı, yeniden istiyor: kutu açık kalsın
  return r;
}
async function yanitla(o, istem, yazi) {
  const yeni = { ...o, messageId: null };
  for (const f of [otopilotYaniti, imzaYaniti, fotoYaniti, tanitimYaniti, vitrinYaniti, planYaniti, ilhamYaniti, takimYaniti, yorumYaniti, telaffuzYaniti]) if (await f(yeni, istem, yazi)) return true;
  return istem.startsWith(FIKIR_ISTEMI) && fikirYaniti(yeni, { text: istem, from: { is_bot: true } }, yazi);
}
async function istemYaz(o, { istem, yazi }) {
  const y = yakalayan(o);
  await yanitla(y.o, istem, yazi);
  return y.mesajlar.length ? sonuc(y.mesajlar) : { ok: false, mesaj: "Senaryo yazılamadı, birazdan tekrar dene." };
}

async function duzenle(o, { alan, id, metin }) {
  const t = Object.hasOwn(ALANLAR, alan) && ALANLAR[alan];
  if (!t || !/^[\w-]{1,40}$/.test(id) || !String(metin || "").trim()) return { ok: false, mesaj: "Boş bırakılamaz." };
  if (alan !== "istek") return duzenleYaz(o, { alan, is: id, metin });
  const is = (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === String(id));
  const yazim = { uc: "duzenle", alan, metin: String(metin), anahtar: `is:${id}`, is: id, ad: is?.baslik || "Yeniden yazılan senaryo" };
  return yazdir(o, yazim, () => duzenleYaz(o, yazim));
}

async function duzenleYaz(o, { alan, is, metin }) {
  const t = ALANLAR[alan];
  const y = yakalayan(o);
  if (!(await duzenlemeYaniti(y.o, `✏️ ${t.ad} • #${is}\n`, String(metin).trim()))) return { ok: false, mesaj: "Metin / işaretiyle başlayamaz." };
  return sonuc(y.mesajlar);
}

// ───────── Sahne önizlemesi ─────────
/** Podsuz taslaklar (onizleme.js): çizim bir dakika sürer, yazara verilir; resimler Telegram'a da gider. */
async function onizle(o, { id }) {
  const is = (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === String(id));
  const engel = is ? await onizlemeEngeli(o, is) : "Bu iş artık kuyrukta değil.";
  if (engel) return { ok: false, mesaj: engel };
  const yazim = { uc: "onizle", anahtar: `is:${is.id}`, is: is.id, ad: is.baslik || kisa(is.konu, 90) };
  const r = await yazdir(o, yazim, () => onizleYaz(o, yazim));
  return r.yazim ? { ...r, mesaj: "Sahneler çiziliyor, bir dakika kadar sürer. Pod açılmaz, ücret yazmaz." } : r;
}
const onizleYaz = (o, { is }) => onizlemeCiz(o, String(is));

/** Tek sahneyi isteğe göre değiştirir; öteki sahneler aynı kalır. iz: sayfanın gördüğü sahne, arada değiştiyse dokunulmaz. */
async function sahne(o, { id, n, iz, metin }) {
  metin = String(metin || "").trim();
  if (!metin) return { ok: false, mesaj: "Boş bırakılamaz." };
  if (metin.startsWith("/")) return { ok: false, mesaj: "Metin / işaretiyle başlayamaz." };
  const is = (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === String(id));
  if (!is || !Number.isInteger(n) || !is.sahne_promptlari?.[n]) return { ok: false, mesaj: is ? "Bu sahne yok." : "Bu iş artık kuyrukta değil." };
  const yazim = { uc: "sahne", n, iz: String(iz || ""), metin, anahtar: `is:${is.id}`, is: is.id, ad: `${is.baslik || kisa(is.konu, 90)}, ${n + 1}. sahne` };
  const r = await yazdir(o, yazim, () => sahneYaz(o, yazim));
  return r.yazim ? { ...r, mesaj: `${n + 1}. sahne değiştiriliyor, birkaç dakika sürebilir. Öteki sahneler aynı kalır.` } : r;
}
async function sahneYaz(o, { is, n, iz, metin }) {
  const y = yakalayan(o);
  await sahneIstegiUygula(y.o, String(is), n, metin, iz);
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
  const son = y.mesajlar.at(-1) || "Bölüm yazılamadı.";
  // Yazım dakikalar sürer: kuyruktaki yeni bölümü başka bir yazım eklemiş olabilir.
  if (!yeni || son.startsWith("⚠️")) return { ok: false, mesaj: son.split("\n")[0], konu };
  return { ok: true, id: yeni.id, mesaj: `${yeni.dizi ? `${yeni.dizi.ad}, ${yeni.dizi.bolum}. bölüm` : "İki yollu hikâye"} kuyruğa eklendi.`, kusurlar: yeni.kusurlar || [] };
}

async function yeniVideo(o, g) {
  const { env, a } = o;
  if ((await a.kuyrukOku(env)).length >= 30) return { ok: false, mesaj: "Kuyruk dolu (30 iş). Önce birkaçını üret veya sil." };
  const kayitli = await a.sihirbazAyar(env);
  let konu = String(g.konu || "").trim().slice(0, 1500);
  let tarz = Object.hasOwn(a.TARZLAR, g.tarz) ? g.tarz : "";
  const ayar = { ...kayitli };
  for (const [k, t] of acikAyarlar()) if (Object.hasOwn(t.degerler, String(g[k]))) ayar[k] = k === "sure" ? Number(g[k]) : g[k];
  ayar.sahne = Math.ceil(ayar.sure / 5);
  const bolum = ["dizi", "secim"].includes(g.tur);
  if (!g.rastgele && !g.dizi && !konu) return { ok: false, mesaj: "Önce konuyu yaz." };
  // Seçimler Telegram'daki sihirbazla ortaktır; yalnız değişen yazılır (KV'nin günlük yazma sınırı var).
  // Rastgele'de süreyi AI seçer, Mert'in kayıtlı süresi değişmez.
  for (const [k, t] of acikAyarlar()) if (ayar[k] !== kayitli[k] && !(k === "sure" && g.rastgele && !bolum)) await env.CHAT_MEMORY.put(t.kv, String(ayar[k]));
  if (g.rastgele) konu = "";
  const ad = konu ? kisa(konu, 90) : g.dizi ? "Dizinin sıradaki bölümü" : { dizi: "Yeni dizi", secim: "İki yollu hikâye" }[g.tur] || "Rastgele video";
  const is = { uc: "yeni", ad, anahtar: g.dizi ? `dizi:${g.dizi}` : konu && `yeni:${konu}`, g: { tur: g.tur, dizi: g.dizi, rastgele: g.rastgele }, konu, tarz, ayar };
  return yazdir(o, is, () => yeniYaz(o, is));
}

async function yeniYaz(ortam, { g, konu, tarz, ayar }) {
  // Kayıt KV'de henüz görünmeyebilir: seçilen ayar doğrudan verilir.
  const o = { ...ortam, env: { ...ortam.env, AYAR: ayar } };
  const { env, a } = o;
  if (["dizi", "secim"].includes(g.tur)) return yeniBolum(o, g, konu);
  let neden = "";
  if (g.rastgele) {
    const karar = await a.ajansKarari(env, 8000, ayar.yayin);
    ({ fikir: konu, tarz, neden } = karar);
    Object.assign(ayar, { sure: karar.sure, yayin: karar.yayin, sahne: Math.ceil(karar.sure / 5) });
  }
  if (!g.rastgele) ayar.istek = konu;
  const paket = await a.uretimPaketi(env, konu, tarz, ayar);
  if (!paket) return { ok: false, mesaj: "Senaryo şu an tamamlanamadı, kuyruğa eklenmedi. Birazdan tekrar dene.", konu };
  const { is, sira } = await a.isEkle(env, konu, tarz, ayar, paket);
  if (!g.rastgele) await a.konuKaydet(env, konu).catch(() => {}); // Rastgele aynı konuyu bir daha önermesin
  return { ok: true, id: is.id, mesaj: `Kuyruğa eklendi, sıra ${sira}.`, neden, kusurlar: paket.kusurlar || [] };
}

/** Key'le girenin uçları: kendi bölümünü okur, video ister. Kurucunun hiçbir ucu ona açılmaz. */
async function kisiUcu(uc, o, k, ham) {
  if (uc === "GET benim") return yanit({ ok: true, ...(await kisiBolumu(o, k)) });
  if (uc === "POST istek") return yanit(await istekGonder(o, k, String(ham.konu || "")));
  return yanit({ ok: false, mesaj: "Burası kurucunun." }, 403);
}

/** Sitenin bütün adresleri: dosyalar, /site/api ve key'siz açılan iki sayfa (gizlilik.js); başka yol için null döner. ortam: o'yu kuran işlev (panelOrtami). */
export async function siteIstegi(request, env, ortam) {
  const yol = new URL(request.url).pathname;
  if (request.method === "GET" && yol === "/") return Response.redirect(new URL("/site/", request.url).href, 302);
  if (yol !== "/site" && !yol.startsWith("/site/")) return gizlilikSayfasi(request);
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_USER_ID) return yanit({ ok: false, mesaj: "Site ayarlı değil." }, 503);
  if (!yol.startsWith("/site/api/")) return siteDosyasi(request, env);
  const uc = `${request.method} ${yol.slice(10)}`;
  const ham = request.method === "POST" ? (await request.json().catch(() => null)) || {} : {};
  if (uc === "POST cikis") return yanit({ ok: true }, 200, CIKIS);
  let kim;
  try {
    kim = uc === "POST giris" ? await girisYap(request, env, ham) : await oturumOku(request, env);
    if (kim?.deneme) await deneyen(ortam(env, env.TELEGRAM_USER_ID), "site", kim.deneme.kisi, kim.deneme.ne, kim.deneme.onemli);
    if (uc === "POST giris") return kim.mesaj ? yanit({ ok: false, mesaj: kim.mesaj }, 401) : yanit({ ok: true }, 200, await oturumCerezi(env, kim));
  } catch {
    return yanit({ ok: false, mesaj: "Şu an bakamıyorum, birazdan yeniden dene." }, 503); // kayıt okunamazsa oturum silinmesin: 401 değil 503
  }
  if (!kim) return yanit({ ok: false, mesaj: "Giriş gerekli." }, 401);
  if (!kim.kurucu) return kisiUcu(uc, ortam(env, kim.k.kisi.id), kim.k, ham).catch((h) => yanit({ ok: false, mesaj: hataYazisi(h).slice(0, 300) }, 500));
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
        return is ? yanit({ ok: true, is, onizleme: await onizlemeOku(o, is) }) : yanit({ ok: false, mesaj: "Bu iş artık kuyrukta değil." }, 404);
      }
      case "GET kare": {
        const is = (await o.a.kuyrukOku(env)).find((k) => String(k.id) === id);
        const resim = is && (await onizlemeResmi(o, is, Number(new URL(request.url).searchParams.get("n") || NaN)));
        return resim ? new Response(resim, { headers: { "Content-Type": "image/jpeg", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" } }) : yanit({ ok: false, mesaj: "Bu resim artık yok." }, 404);
      }
      case "GET kayit": {
        const [yedek, tekrar] = await Promise.all([o.a.kvGet(env, `is_yedek:${id}`), o.a.kvGet(env, `yt_tekrar:${id}`)]);
        return yanit({ ok: true, yedek: Boolean(yedek), tekrar: Boolean(tekrar) });
      }
      case "POST komut":
        return yanit(await komut(o, String(govde.komut || "")));
      case "POST ekran":
        return yanit(await ekran(o, govde));
      case "POST duzenle":
        return yanit(await (govde.alan === "dizi" ? diziAdi : duzenle)(o, govde));
      case "POST onizle":
        return yanit(await onizle(o, govde));
      case "POST sahne":
        return yanit(await sahne(o, govde));
      case "POST yeni":
        return yanit(await yeniVideo(o, govde));
    }
    return yanit({ ok: false, mesaj: "Böyle bir uç yok." }, 404);
  } catch (h) {
    return yanit({ ok: false, mesaj: hataYazisi(h).slice(0, 300) }, 500);
  }
}
