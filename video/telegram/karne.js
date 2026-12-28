/**
 * Haftalık ve aylık karne (/karne), karneye göre kendini ayarlama ve patlayan video haberi.
 *
 * Üç saatte bir son 50 videonun izlenmesi ölçülür (YouTube kotasından 3 birim). Bir video son 24 saatte, kanalın tipik videosunun
 * bütün ömründe aldığının iki katını alırsa ya da 1.000, 10.000... izlenmeyi geçerse Mert'e bir kez haber gider. Pazartesi sabahı haftalık,
 * ayın birinde aylık karne gelir. Haftalık karne en çok tutan süreyi video ayarına, en çok tutan saati yayın takvimine (otomatik yayında
 * otopilota) yazar, "Geri Al" düğmesiyle; tutan tarz ve süre konu seçen yapay zekâya söylenir (kanal_dersi, tutanDersi).
 * Kayıtlar: video_olcum { ts, olcum: [{ ts, v: { videoId: izlenme } }], haber: { videoId: [patladı, kademe] } }, karne_gun, karne_kapali,
 * karne_ogrenme "kapali", karne_geri { sure, saat, otopilot }, karne_ret { sure, saat } (geri alınan ayar yeniden önerilmez).
 */
import { VIDEO_AYAR } from "./ayar.js";
import { acilislariOlc, tutmayanlar } from "./acilis.js";
import { basliklariOlc, gerideKalanlar } from "./baslik.js";
import { ANA, baglanti, ciz, dugme, e, gecmisOku, gun, isaretli, ist, kanalOku, kisa, para, say, sonVideolar, tarih, videoAdresi } from "./panel.js";
import { kazancSatiri } from "./hedef.js";
import { otopilotAyari, otopilotSaati, otopilotSaatiYaz } from "./otopilot.js";
import { sosyalKarnesi } from "./sosyal_karne.js";
import { TAKVIM_SAATLERI, takvimSaatleri } from "./takvim.js";

const SAAT = 3600000;
const GUN = 24 * SAAT;
const OLCUM_MS = 3 * SAAT - 10 * 60000; // zamanlayıcı 15 dakikada bir çalışır, tur birkaç dakika erken gelebilir
const KARNE_SAATI = 10; // pazartesi ve ayın biri, İstanbul
const KADEMELER = [1000, 10000, 100000, 1000000];
const EN_AZ_IZLENME = 100; // altında oran büyük çıksa da rastlantıdır
const EN_AZ_VIDEO = 5; // "tipik video" bundan azıyla bilinmez
const GRUP_VIDEO = 4; // bir saat, tarz ya da süre en az bu kadar videoyla kıyasa girer

const oku = (o, k, v = null) => o.a.kvGet(o.env, k, v, "json");
const orta = (d) => {
  const s = [...d].sort((x, y) => x - y), n = s.length >> 1;
  return s.length % 2 ? s[n] : (s[n - 1] + s[n]) / 2;
};

/** YouTube'dan herkese açık son videolar; okunamazsa null. */
export async function videolariOku(o) {
  const token = await o.a.ytAccessToken(o.env);
  const kanal = token ? await kanalOku(o, token) : null;
  if (!kanal) return null;
  const liste = await sonVideolar(token, kanal.liste, 50);
  if (!liste.length && kanal.video) return null; // kanalda video var ama liste gelmedi: boş ölçüm yazılırsa izlenme geçmişi bozulur
  return { kanal, videolar: yayindakiler(liste) };
}

const sayi = (x) => Number(x || 0);
/** YouTube yanıtından herkese açık videolar, karnenin kullandığı alanlarla. */
const yayindakiler = (liste) =>
  liste
    .filter((x) => x.status?.privacyStatus === "public")
    .map((x) => ({ id: x.id, baslik: x.snippet?.title || "", ts: Date.parse(x.snippet?.publishedAt) || 0, izlenme: sayi(x.statistics?.viewCount), begeni: sayi(x.statistics?.likeCount), yorum: sayi(x.statistics?.commentCount) }));

/** Videonun `sure` önceki ölçümden bugüne aldığı izlenme. O gün yayında değilse hepsi, ölçüm yoksa null. */
export function artis(v, olcum, sure, pay, simdi) {
  if (v.ts > simdi - sure) return v.izlenme;
  const uzak = (x) => Math.abs(simdi - x.ts - sure);
  const eski = olcum.filter((x) => uzak(x) <= pay && x.v[v.id] !== undefined).sort((x, y) => uzak(x) - uzak(y))[0];
  return eski ? Math.max(0, v.izlenme - eski.v[v.id]) : null;
}

/** Kanalın öteki, izlenmesi oturmuş videolarının ortancası; EN_AZ_VIDEO'dan azsa null. */
export function tipikIzlenme(videolar, id, simdi) {
  const d = videolar.filter((x) => x.id !== id && x.ts < simdi - 3 * GUN).map((x) => x.izlenme);
  return d.length >= EN_AZ_VIDEO ? orta(d) : null;
}

/** Haber değeri olan videolar ve yeni haber kaydı. Hiç kayıt yokken var olan kademeler bildirilmiş sayılır: eski videolar için mesaj yağmaz. */
export function haberleriBul(videolar, kayit, simdi = Date.now()) {
  const eski = kayit?.haber, haber = {}, liste = [];
  for (const v of videolar) {
    const [patlamisti = 0, kademesi = 0] = eski?.[v.id] || [];
    const kademe = KADEMELER.filter((k) => v.izlenme >= k).length;
    const tipik = tipikIzlenme(videolar, v.id, simdi);
    const son24 = artis(v, kayit?.olcum || [], GUN, 6 * SAAT, simdi);
    const patladi = !patlamisti && tipik !== null && son24 !== null && son24 >= Math.max(EN_AZ_IZLENME, 2 * tipik);
    const gecti = eski && kademe > kademesi ? KADEMELER[kademe - 1] : 0;
    if (patladi || gecti) liste.push({ v, son24, tipik, patladi, gecti });
    haber[v.id] = [patlamisti || Number(patladi), Math.max(kademe, kademesi)];
  }
  return { liste, haber };
}

/** Son 30 saatin ölçümleri olduğu gibi, öncesinde günde bir tanesi, en çok 9 gün saklanır. */
function olcumEkle(olcum, videolar, simdi) {
  const gunler = new Set();
  return [...olcum, { ts: simdi, v: Object.fromEntries(videolar.map((v) => [v.id, v.izlenme])) }].filter((x) => {
    if (x.ts > simdi - 30 * SAAT) return true;
    const ilk = !gunler.has(gun(x.ts));
    gunler.add(gun(x.ts));
    return ilk && x.ts > simdi - 9 * GUN;
  });
}

async function devamDugmesi(o, gecmis, videoId, ad) {
  const k = gecmis.find((x) => x.videoId === videoId);
  const is = k && (await oku(o, `is_yedek:${k.id}`)); // senaryosu 30 gün saklanır, filmin devamı yazılmaz
  return is && !is.bolumler ? dugme(ad, `+/devam ${k.id}`, "success") : null;
}

async function haberGonder(o, { v, son24, tipik, patladi, gecti }) {
  const saat = Math.max(1, Math.round((Date.now() - v.ts) / SAAT));
  const devam = await devamDugmesi(o, await gecmisOku(o), v.id, "🎬 Devamını Çek");
  await ciz(
    o,
    [
      patladi ? "🔥 <b>VİDEON PATLIYOR</b>" : `🏆 <b>${say(gecti)} İZLENMEYİ GEÇTİ</b>`,
      `<b>${e(kisa(v.baslik, 100))}</b>`,
      "",
      patladi ? `${saat <= 24 ? `Yayına gireli ${saat} saat oldu ve` : "Son 24 saatte"} <b>${say(son24)}</b> izlenme aldı. Kanalın tipik videosu bugüne kadar toplam ${say(Math.round(tipik))} aldı.` : null,
      `👁 ${say(v.izlenme)}  👍 ${say(v.begeni)}  💬 ${say(v.yorum)}`,
      "",
      v.yorum ? "İzleyici buradayken yorumlara yanıt verebilir, hikâyenin devamını çekebilirsin." : "İzleyici buradayken hikâyenin devamını çekebilirsin.",
    ],
    [devam ? [devam] : null, [baglanti("▶️ İzle", await videoAdresi(o, v.id)), v.yorum ? dugme("💬 Yorumlar", "+/yorumlar") : dugme("🎬 Videoyu Aç", `+/yt ${v.id}`)], [dugme("🏅 Karne", "+/karne"), dugme("🔕 Bu Haberleri Kapat", "+/karne haber kapat")]]
  );
}

/** Yeterince videosu olan gruplardan biri ötekilerin en az 1,5 katı izleniyorsa o grup ve kaç katı olduğu. */
function enIyiGrup(videolar, grupla) {
  const gruplar = Object.groupBy(videolar.filter((v) => grupla(v) !== undefined), grupla);
  const adaylar = Object.entries(gruplar).filter(([, d]) => d.length >= GRUP_VIDEO).map(([ad, d]) => ({ ad, orta: orta(d.map((v) => v.izlenme)) })).sort((x, y) => y.orta - x.orta);
  if (adaylar.length < 2 || adaylar[0].orta < EN_AZ_IZLENME) return null;
  const kalan = orta(Object.entries(gruplar).filter(([ad]) => ad !== adaylar[0].ad).flatMap(([, d]) => d.map((v) => v.izlenme)));
  const kat = adaylar[0].orta / Math.max(1, kalan);
  if (kat < 1.5) return null;
  return { ad: adaylar[0].ad, kat: kat.toLocaleString("tr-TR", { maximumFractionDigits: 1 }), ortalar: Object.fromEntries(Object.entries(gruplar).map(([ad, d]) => [ad, orta(d.map((v) => v.izlenme))])) };
}

/** Kanalın kendi sonuçlarından en çok tutan yayın saati, tarz ve süre. İzlenmesi oturmamış yeni video sayılmaz. */
export function neTutuyor(videolar, gecmis, simdi = Date.now()) {
  const d = videolar.filter((v) => v.ts < simdi - 3 * GUN && v.ts > simdi - 60 * GUN);
  const kaydi = (v) => gecmis.find((k) => k.videoId === v.id);
  return {
    saat: enIyiGrup(d, (v) => { const t = ist(v.ts); return TAKVIM_SAATLERI.find((s) => Math.abs(t.getUTCHours() + t.getUTCMinutes() / 60 - s) < 1.5); }),
    tarz: enIyiGrup(d, (v) => { const x = kaydi(v)?.tarz; return x && x !== "tanitim" ? x : undefined; }),
    sure: enIyiGrup(d, (v) => kaydi(v)?.sure || undefined),
  };
}

/** Konu seçen yapay zekâya, kanalın son videolarının (sonVideolar yanıtı) öğrettiği tarz ve süre; yeterli video yoksa ya da Mert kapattıysa boş. */
export async function tutanDersi(o, liste) {
  if ((await o.a.kvGet(o.env, "karne_ogrenme")) === "kapali") return "";
  const { tarz, sure } = neTutuyor(yayindakiler(liste), await gecmisOku(o));
  const d = [tarz && `"${tarz.ad}" tarzındaki videolar ötekilerin ${tarz.kat} katı`, sure && `${sure.ad} saniyelik videolar ötekilerin ${sure.kat} katı`].filter(Boolean);
  return d.length ? `Bu kanalda ${d.join(", ")} izleniyor: adaylardan en az biri buna uysun, eşit güçteki adaylardan bunu öne al.\n` : "";
}

/** Karnenin önerdiği ayarlar: { sure, saat, otopilot }. Zaten öyleyse ya da Mert bir kez geri aldıysa önerilmez. */
async function oneri(o, t) {
  const [ayar, saatler, mod, ret, oto] = await Promise.all([o.a.sihirbazAyar(o.env), takvimSaatleri(o), o.a.yayinModu(o.env), oku(o, "karne_ret", {}), otopilotAyari(o)]);
  const s = {};
  if (t.sure && VIDEO_AYAR.sure.degerler[t.sure.ad] && Number(t.sure.ad) !== ayar.sure && ret.sure !== t.sure.ad) s.sure = { eski: ayar.sure, yeni: Number(t.sure.ad) };
  if (t.saat && mod === "takvim" && !saatler.includes(Number(t.saat.ad)) && ret.saat !== t.saat.ad) {
    // Günlük video sayısı değişmez: en az izlenen saatin yerine geçer. Ölçülmemiş saatten önce ölçülüp zayıf çıkan bırakılır.
    const zayif = [...saatler].sort((x, y) => (t.saat.ortalar[x] ?? Infinity) - (t.saat.ortalar[y] ?? Infinity))[0];
    s.saat = { eski: saatler, yeni: [...saatler.filter((x) => x !== zayif), Number(t.saat.ad)].sort((x, y) => x - y), zayif };
  }
  // Otomatik yayında video bitince çıkar: yayın saatini üretimin saati belirler.
  const pilot = otopilotSaati(oto);
  if (t.saat && mod === "auto" && pilot && pilot !== saatAdi(t.saat.ad) && ret.saat !== t.saat.ad) s.otopilot = { eski: pilot, yeni: saatAdi(t.saat.ad) };
  return s;
}
const saatAdi = (s) => `${String(s).padStart(2, "0")}:00`;
const oneriSatirlari = (n) => [
  n.sure && `⏱ Yeni videolar ${n.sure.eski} yerine ${n.sure.yeni} saniye${n.sure.yeni > n.sure.eski ? " (üretimi ve maliyeti de uzar)" : ""}`,
  n.saat && `🗓 Yayın takviminde ${saatAdi(n.saat.zayif)} yerine ${saatAdi(n.saat.yeni.find((x) => !n.saat.eski.includes(x)))}`,
  n.otopilot && `✈️ Otopilot ${n.otopilot.eski} yerine ${n.otopilot.yeni} saatinde üretir`,
].filter(Boolean);

async function uygula(o, n) {
  const kv = o.env.CHAT_MEMORY;
  await kv.put("karne_geri", JSON.stringify(n));
  if (n.otopilot) await otopilotSaatiYaz(o, n.otopilot.yeni);
  if (n.sure) await kv.put(VIDEO_AYAR.sure.kv, String(n.sure.yeni));
  if (n.saat) await kv.put("yayin_takvim", JSON.stringify({ saatler: n.saat.yeni }));
}
/** Son uygulananı geri alır ve bir daha önermez. Mert arada ayarı kendisi değiştirdiyse onunki kalır. */
async function geriAl(o) {
  const kv = o.env.CHAT_MEMORY;
  const [g, ret, ayar, saatler] = await Promise.all([oku(o, "karne_geri"), oku(o, "karne_ret", {}), o.a.sihirbazAyar(o.env), takvimSaatleri(o)]);
  if (!g) return "Geri alınacak bir ayar yok.";
  if (g.sure && ayar.sure === g.sure.yeni) await kv.put(VIDEO_AYAR.sure.kv, String(g.sure.eski));
  if (g.saat && String(saatler) === String(g.saat.yeni)) await kv.put("yayin_takvim", JSON.stringify({ saatler: g.saat.eski }));
  if (g.otopilot && otopilotSaati(await otopilotAyari(o)) === g.otopilot.yeni) await otopilotSaatiYaz(o, g.otopilot.eski);
  const saat = g.otopilot ? Number(g.otopilot.yeni.slice(0, 2)) : g.saat?.yeni.find((x) => !g.saat.eski.includes(x));
  await kv.put("karne_ret", JSON.stringify({ ...ret, ...(g.sure ? { sure: String(g.sure.yeni) } : {}), ...(saat ? { saat: String(saat) } : {}) }));
  await kv.delete("karne_geri");
  return "↩️ Geri aldım, bunları bir daha kendiliğimden değiştirmem.";
}

const oran = (yeni, eski) => (eski > 0 ? `, %${Math.abs(Math.round((100 * (yeni - eski)) / eski))} ${yeni >= eski ? "artış" : "düşüş"}` : "");
const kiyas = (yeni, eski, ad) => (eski === null ? "" : ` (önceki ${ad} ${isaretli(eski)}${oran(yeni, eski)})`);

/** gunler: 7 ya da 30. otomatik: zamanlayıcının karnesi; haftalık olanda önerilen ayarlar hemen uygulanır. */
async function karneEkrani(o, { gunler = 7, not = "", kapali: yeniKapali, ogrenme: yeniOgrenme, otomatik = false } = {}) {
  const simdi = Date.now(), ay = gunler === 30;
  const [okunan, denenen, acilisDeneme, koc, gunluk, gecmis, kayit, kapaliKv, ogrenmeKv] = await Promise.all([videolariOku(o), oku(o, "baslik_deneme", {}), oku(o, "acilis_deneme", {}), oku(o, "koc"), oku(o, "kanal_gunluk", []), gecmisOku(o), oku(o, "video_olcum"), o.a.kvGet(o.env, "karne_kapali"), o.a.kvGet(o.env, "karne_ogrenme")]);
  // Az önce yazılan değer KV'den eski okunabilir: ekran onu elden alır.
  const kapali = yeniKapali ?? Boolean(kapaliKv), ogrenme = yeniOgrenme ?? ogrenmeKv !== "kapali";
  const baslik = `🏅 <b>${ay ? "AYLIK" : "HAFTALIK"} KARNE</b>`;
  const alt = [
    [dugme(`${ay ? "" : "✅ "}7 gün`, "/karne"), dugme(`${ay ? "✅ " : ""}30 gün`, "/karne 30")],
    [dugme(kapali ? "🔔 Haberleri Aç" : "🔕 Haberleri Kapat", `/karne haber ${kapali ? "ac" : "kapat"}`), dugme(ogrenme ? "🧠 Kendini Ayarlar: açık" : "🧠 Kendini Ayarlar: kapalı", `/karne ogren ${ogrenme ? "kapat" : "ac"}`)],
    [dugme("🔄 Yenile", ay ? "/karne 30" : "/karne"), ANA],
  ];
  if (!okunan) return ciz(o, [not ? `${not}\n` : null, baslik, "YouTube verisi şu an alınamadı. Birazdan yenile."], alt);
  const { kanal, videolar } = okunan;

  // Günlük ölçümler gece yarısı yapılır; bu geceki ile `gunler` gün öncekinin farkı tam o kadar günü verir.
  const [bu, once, dahaOnce] = [0, gunler, 2 * gunler].map((n) => gunluk.find((x) => x.gun === gun(simdi - n * GUN)));
  const fark = (alan) => [(bu || kanal)[alan] - once[alan], dahaOnce ? once[alan] - dahaOnce[alan] : null, ay ? "ay" : "hafta"];
  const s = [not ? `${not}\n` : null, `${baslik}  •  ${tarih(simdi - gunler * GUN).slice(0, 5)} - ${tarih(simdi - GUN).slice(0, 5)}`, ""];
  if (once) {
    const [izlenme, abone] = [fark("izlenme"), fark("abone")];
    s.push(`👁 <b>${isaretli(izlenme[0])}</b> izlenme${kiyas(...izlenme)}`, `👥 <b>${isaretli(abone[0])}</b> abone${kiyas(...abone)}`);
  } else s.push(`👁 ${say(kanal.izlenme)} izlenme • 👥 ${say(kanal.abone)} abone`, `${ay ? "Aylık" : "Haftalık"} artış, ${gunler} günlük ölçüm birikince görünür.`);
  const uretilen = gecmis.filter((k) => k.ts > simdi - gunler * GUN && k.durum !== "hata");
  s.push(`🎬 ${videolar.filter((v) => v.ts > simdi - gunler * GUN).length} video yayınlandı • ${uretilen.length} video üretildi${uretilen.length ? ` (${para(uretilen.reduce((t, k) => t + (k.usd || 0), 0))})` : ""}`);

  const kazanc = await kazancSatiri(o);
  if (kazanc) s.push(kazanc);
  s.push(...(await sosyalKarnesi(o, gunler)));

  const artanlar = videolar.map((v) => ({ ...v, artan: artis(v, kayit?.olcum || [], gunler * GUN, 1.5 * GUN, simdi) })).filter((v) => v.artan > 0).sort((x, y) => y.artan - x.artan).slice(0, 3);
  if (artanlar.length) s.push("", `<b>${ay ? "Ayın" : "Haftanın"} videoları</b>`, ...artanlar.map((v, i) => `${["🥇", "🥈", "🥉"][i]} ${e(kisa(v.baslik, 70))}\n     👁 ${isaretli(v.artan)} izlenme`));

  const t = neTutuyor(videolar, gecmis, simdi);
  const tutan = [
    t.saat && `⏰ ${t.saat.ad}:00 civarında çıkanlar ${t.saat.kat} kat çok izleniyor`,
    t.tarz && `🎨 ${e(o.a.TARZLAR[t.tarz.ad]?.ad || t.tarz.ad)} tarzı ${t.tarz.kat} kat çok izleniyor`,
    t.sure && `⏱ ${t.sure.ad} saniyelik videolar ${t.sure.kat} kat çok izleniyor`,
  ].filter(Boolean);
  if (tutan.length) s.push("", `<b>Kanalında ne tutuyor</b> (son 60 gün, en az ${GRUP_VIDEO}'er video)`, ...tutan);
  else s.push("", "🧠 Hangi saat, tarz ve sürenin tuttuğunu söylemek için henüz yeterli video yok.");

  const n = ogrenme && !ay ? await oneri(o, t) : {};
  const satirlar = oneriSatirlari(n);
  if (satirlar.length && otomatik) await uygula(o, n);
  if (ogrenme && t.tarz) s.push("", "🧠 Yeni konular seçilirken bu tarz öne alınıyor.");
  if (satirlar.length) s.push("", `<b>${otomatik ? "🧠 Buna göre ayarladım" : "💡 Buna göre önerim"}</b>`, ...satirlar);
  const geride = gerideKalanlar(videolar, denenen, simdi).length;
  // Rapor yokken tutmayanlar da gerideKalanlar'dan gelir: aynı videolar için ikinci düğme çıkmaz.
  const acilis = tutmayanlar({ videolar, koc, gecmis, deneme: acilisDeneme, simdi }).filter((v) => v.oran).length;
  const devam = artanlar.length ? await devamDugmesi(o, gecmis, artanlar[0].id, `🎬 ${ay ? "Ayın" : "Haftanın"} Videosunun Devamını Çek`) : null;
  await ciz(o, s, [
    satirlar.length ? [otomatik ? dugme("↩️ Ayarı Geri Al", "+/karne geri") : dugme("🧠 Uygula", "/karne uygula", "success")] : null,
    devam ? [devam] : null,
    geride ? [dugme(`💡 Geride Kalan ${geride} Videoya Yeni Başlık`, "+/basliklar")] : null,
    acilis ? [dugme(`🎣 İlk Sahnede Bırakılan ${acilis} Videoya Başka Açılış`, "+/acilis")] : null,
    [dugme("📊 İstatistik", "+/istatistik"), dugme("🗓 Yayın Takvimi", "+/takvim")],
    kazanc ? [dugme("💵 Para Kazanma Yolu", "+/kazanc")] : null,
    ...alt,
  ]);
}

/** Karne komutuysa çalıştırıp true döner. */
export async function karneKomutu(cmd, parts, o) {
  if (cmd !== "/karne") return false;
  const [, is = "", deger = ""] = parts;
  const kv = o.env.CHAT_MEMORY;
  const ac = deger === "ac";
  if (is === "haber" && (ac || deger === "kapat")) {
    await (ac ? kv.delete("karne_kapali") : kv.put("karne_kapali", "1"));
    await karneEkrani(o, { kapali: !ac, not: ac ? "🔔 Bir video patlayınca, her pazartesi ve her ayın birinde haber vereceğim." : "🔕 Patlayan video haberi ve kendiliğinden gelen karne kapandı. Karneyi buradan yine açabilirsin." });
  } else if (is === "ogren" && (ac || deger === "kapat")) {
    await (ac ? kv.delete("karne_ogrenme") : kv.put("karne_ogrenme", "kapali"));
    await karneEkrani(o, { ogrenme: ac, not: ac ? "🧠 Her pazartesi süreyi ve yayın saatini en çok izlenene göre ayarlarım, tutan tarzı öne alırım." : "🧠 Kendini ayarlama kapandı, ayarlar sen değiştirmedikçe kalır." });
  } else if (is === "uygula") {
    const okunan = await videolariOku(o);
    const n = okunan ? await oneri(o, neTutuyor(okunan.videolar, await gecmisOku(o))) : {};
    const satirlar = oneriSatirlari(n);
    if (satirlar.length) await uygula(o, n);
    await ciz(o, satirlar.length ? ["🧠 <b>AYARLADIM</b>", ...satirlar] : ["Şu an uygulanacak bir öneri yok."], [satirlar.length ? [dugme("↩️ Ayarı Geri Al", "/karne geri")] : null, [dugme("🏅 Karne", "/karne"), ANA]]);
  } else if (is === "geri") await ciz(o, [await geriAl(o)], [[dugme("🏅 Karne", "/karne"), dugme("🎛 Video Ayarları", "/video_ayar")], [ANA]]);
  else await karneEkrani(o, { gunler: is === "30" ? 30 : 7 });
  return true;
}

/**
 * Üç saatte bir ölçer, değeri olan videoyu haber verir; pazartesi ve ayın biri sabahı karneyi yollar. Haberler kapalıyken ölçüm sürer.
 * İşi yazar yapar: zamanlayıcının 10 ms'lik işlemci hakkı videoları ayrıştırmaya yetmez. yazaraVer yazarın içinde false döner.
 */
export async function karneZamanlayici(o) {
  const simdi = Date.now();
  const [kayit, kapali] = await Promise.all([oku(o, "video_olcum"), o.a.kvGet(o.env, "karne_kapali")]);
  const t = ist(simdi);
  const [pazartesi, ayBasi, olc] = [t.getUTCDay() === 1, t.getUTCDate() === 1, simdi - Number(kayit?.ts || 0) >= OLCUM_MS];
  const karne = !kapali && (pazartesi || ayBasi) && t.getUTCHours() === KARNE_SAATI && (await o.a.kvGet(o.env, "karne_gun")) !== gun(simdi);
  if (!(olc || karne) || (await o.a.yazaraVer(o.env, "karne", { karne: true }))) return;
  if (olc) {
    const okunan = await videolariOku(o);
    if (okunan) {
      const { liste, haber } = haberleriBul(okunan.videolar, kayit, simdi);
      // Önce kayıt: mesaj yarıda kalırsa aynı haber her 15 dakikada yinelenmesin.
      await o.env.CHAT_MEMORY.put("video_olcum", JSON.stringify({ ts: simdi, olcum: olcumEkle(kayit?.olcum || [], okunan.videolar, simdi), haber }));
      if (!kapali) for (const h of liste.slice(0, 3)) await haberGonder(o, h);
      await basliklariOlc(o, okunan.videolar, !kapali, simdi);
      await acilislariOlc(o, okunan.videolar, !kapali, simdi);
    }
  }
  if (!karne) return;
  await o.env.CHAT_MEMORY.put("karne_gun", gun(simdi), { expirationTtl: 8 * 86400 });
  if (pazartesi) await karneEkrani(o, { otomatik: true });
  if (ayBasi) await karneEkrani(o, { gunler: 30, otomatik: true });
}
