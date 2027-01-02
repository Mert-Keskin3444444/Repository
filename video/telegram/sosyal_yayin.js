/**
 * Bağlı hesaplara yükleme: biten her video için hesap başına bir iş açılır, zamanlayıcı işi adım adım bitirir.
 *
 * Adımlar: bekler (YouTube'da yayınlanmasını) → planli (vakti belli) → gonderildi (Buffer'a verildi) → yayinda; ya da hata, iptal.
 * Her adımın sonucu hemen yazılır: bot arada kesilirse kaldığı yerden sürer, aynı video aynı hesaba iki kez yüklenmez.
 * Kayıtlar (kv.js ORTAK): sosyal_hesap { baglantilar: [{ id, sahip, gizli }], hesaplar: [{ id, b, org, kanal, platform, ad, acik, plan }] }
 * (doğrudan bağlı YouTube kanalında b ve org yerine kendi izni durur: gizli; Telegram kanalında ikisi de yoktur, sosyal_telegram.js),
 * sosyal_is [{ id, v: videonun kimliği (paylas.js), h: hesap, durum, ts, medya, gonderi, link, hata, son: kapandığı an, dolu: hesabın sırası
 * doluydu, video girmedi }]; kapanan eski işler yazı olarak durur (isPaketle).
 * kimlikler { kanal: hesap no }: kaldırılıp yeniden bağlanan hesap eski numarasını alır, gitmiş videolar ona yeniden gitmez.
 * Bağlantı tek olumsuz yanıtla kopmuş sayılmaz: b.ret ve h.yok art arda kaç yoklamanın olumsuz olduğudur (sosyal.js yenile).
 */
import { coz } from "./anahtar.js";
import { YuklemeHatasi, gonderiAra, gonderiKur, gonderiOku, videoHazirMi, videoyuVer } from "./buffer.js";
import { hataYaz } from "./kaset.js";
import { kapidaMi } from "./kalite_kapisi.js";
import { ciz, dugme, e, gun, hataYazisi, izlemeAdresi, kisa } from "./panel.js";
import { hazirYazi, paylasAdresi, paylasListe, paylasMeta, yapayMi } from "./paylas.js";
import { hesapAdi, isPaketiAc, isPaketle, PLATFORMLAR, SURUMLER } from "./sosyal_platform.js";
import { kanalaKoy } from "./sosyal_telegram.js";
import { yaziHazirla } from "./sosyal_yazi.js";
import { kanaldaBitir, kanaldaSor, kanalaYukle, kanalJetonu } from "./sosyal_youtube.js";
import { bosSaatler, gunluSaat } from "./takvim.js";

const DAKIKA = 60000;
const ONCE_MS = 20 * DAKIKA; // zamanlayıcı 15 dakikada bir çalışır: vakti yaklaşan video Buffer'a tam saatiyle verilir
const KILIT_MS = 3 * DAKIKA;
const EN_COK_DENEME = 5;
const ANAHTAR_DENEME = 3;
const SUSKUN_MS = 2 * 3600000;
const TUR_ISI = 6; // Cloudflare bir çalışmada 50 dış isteğe izin verir, bir iş en çok altı ister; kalanı 15 dakika sonraki tur alır
const SAKLANAN_IS = 60;
const SIRA_ALANI = 120 * 1024 * 1024; // kopyaların 200 MiB'ının (paylas.js) kalanı, beklemeden gidecek yeni videolarındır
const KOTA_HABERI_SN = 3600;
const ANI_MS = 31 * 86400000; // videonun kopyası 30 gün durur: o sürede hangi hesaba gittiği unutulursa ikinci kez yüklenirdi
const KOPYA_YOK = "videonun kopyası artık botta yok (30 gün saklanır)";
const SUREN = ["bekler", "planli", "gonderildi"];

/** Botun asıl kanalı. Üretilen videoyu oraya pod yükler; burada yalnız Mert'in bota attığı video için hesap sayılır. */
const ANA_KANAL = { id: "ana", platform: "youtube", ad: "ana kanalın", acik: true, plan: null, ana_kanal: true };
const hesapBul = (hesaplar, id) => (id === ANA_KANAL.id ? ANA_KANAL : hesaplar.find((h) => h.id === id));
const hesaplari = (hesaplar, meta) => (meta?.kendi ? [ANA_KANAL, ...hesaplar] : hesaplar);
/** Öteki dildeki sürüm (dil.js) yalnız o dilin hesabına, Türkçesi Türkçe hesaplara gider; Mert'in kendi videosu hepsine. */
export const diliUyar = (h, meta) => Boolean(meta?.kendi) || (h.dil || "tr") === (meta?.dil || "tr");

const oku = (o, k, v = null) => o.a.kvGet(o.env, k, v, "json");
/** yazmak: üstüne yazılacak. Okunamayan kayıt boş sayılıp yazılırsa bütün hesaplar silinirdi: o zaman hata verilir. */
export const hesapOku = async (o, yazmak = false) => {
  const kayit = { baglantilar: [], hesaplar: [], ...(yazmak ? await o.env.CHAT_MEMORY.get("sosyal_hesap", { type: "json", kesin: true }) : await oku(o, "sosyal_hesap", {})) };
  return { ...kayit, kimlikler: { ...Object.fromEntries(kayit.hesaplar.map((h) => [h.kanal, h.id])), ...kayit.kimlikler } };
};
export const hesapYaz = (o, v) => o.env.CHAT_MEMORY.put("sosyal_hesap", JSON.stringify(v));
/** Süren ve yeni kapanan işler; eskiler aralarında yazı olarak durur, hiçbir koşula uymazlar. */
export const isOku = (o) => oku(o, "sosyal_is", []);
/** Eskiler de açılmış olarak; v: yalnız o videonunkiler açılır. */
export const isHepsi = async (o, v = "") => (await isOku(o)).map((i) => (typeof i === "string" && i.includes(v && `|${v}.`) ? isPaketiAc(i) : i));
export const olcumOku = (o) => oku(o, "sosyal_olcum", { ts: 0, isler: {} });
/** Kapanan işlerin son 60'ı bütünüyle, eskileri yalnız nereye gittiği ve gönderisiyle saklanır: 30 günlük sonuçlar gönderiden okunur. */
export const isYaz = (o, isler) => {
  const simdi = Date.now();
  const acik = isler.filter((i) => typeof i !== "string");
  for (const i of acik) i.son = SUREN.includes(i.durum) ? undefined : i.son || simdi;
  const tam = new Set([...acik.filter((i) => i.son).slice(-SAKLANAN_IS), ...acik.filter((i) => !i.son || i.durum === "hata")]);
  const kalan = isler.filter((i) => tam.has(i) || (i.son ?? parseInt(i, 10)) > simdi - ANI_MS).map((i) => (tam.has(i) || typeof i === "string" ? i : isPaketle(i)));
  return o.env.CHAT_MEMORY.put("sosyal_is", JSON.stringify(kalan));
};
/** Yazmadan hemen önce yeniden okur: yükleme sürerken Mert'in ya da zamanlayıcının değiştirdiği öteki işler korunur. */
async function guncelle(o, id, degisen) {
  const isler = await isOku(o);
  const is = isler.find((i) => i.id === id);
  if (is) await isYaz(o, (Object.assign(is, degisen), isler));
  return is;
}

/** Hesabın neden yükleme alamadığı; sorun yoksa boş. */
export const engeli = (h) =>
  h.ana ? "botun zaten yüklediği ana kanal"
    : h.kopuk ? (h.platform === "telegram" ? `${h.neden}, yeniden bağla` : h.gizli ? "YouTube izni kapanmış, yeniden bağla" : h.yok ? "Buffer'da artık görünmüyor, orada yeniden ekle" : "Buffer'da bağlantısı kopmuş, orada yeniden bağla")
      : h.kilitli ? "Buffer'ın ücretsiz planı en çok 3 hesap alır, bu hesap kilitli"
        : h.kisisel ? "kişisel Instagram hesabı, otomatik yükleme almaz"
          : "";
export const acikMi = (h) => h.acik && !engeli(h);
/** Paylaşılmayı bekleyen videolar: kopyaları yer açmak için silinmez. */
export const bekleyenVideolar = async (o) => new Set((await isOku(o)).filter((i) => SUREN.includes(i.durum)).map((i) => i.v));

// ───────── Zaman ─────────
/** Hesabın kendi günleri ve saatlerinde, dolu olmayan ilk an. Planı yoksa hemen. */
export function vakti(hesap, isler, simdi = Date.now()) {
  if (!hesap.plan) return simdi;
  const dolu = isler.filter((i) => i.h === hesap.id && ["planli", "gonderildi"].includes(i.durum));
  return bosSaatler(hesap.plan.saatler, dolu, 200, simdi).find((ts) => hesap.plan.gunler.includes(new Date(`${gun(ts)}T00:00:00Z`).getUTCDay())) ?? simdi;
}

/** Süren bir şeyi giderek seyrek sordurur: her istek Buffer'ın aylık hakkından düşer. İki saat dolunca bir kez daha sorulur ve karar verilir. */
const seyrek = (basi, simdi = Date.now()) => ({ sonra: Math.max(simdi + DAKIKA, Math.min(simdi + (simdi - basi), basi + SUSKUN_MS + DAKIKA)) });

/**
 * Seçilen saatleri günlük video sayısına yetmeyen hesabın sırası her gün uzar; kopyaları alanı doldurunca hiçbir hesap yeni video alamazdı.
 * Alanın çoğu bekleyenlerle doluysa sırasında zaten video olan böyle bir hesaba yenisi girmez, kartında ve hesap ekranında yazar.
 */
async function siraDolu(o, v, hesaplar) {
  if (!hesaplar.some((h) => h.plan)) return () => false;
  const bekleyen = await bekleyenVideolar(o);
  const alan = (await paylasListe(o.env)).reduce((t, k) => t + (k.id !== v && bekleyen.has(k.id) ? k.boyut : 0), 0);
  return (h, isler) => alan > SIRA_ALANI && Boolean(h.plan) && isler.some((i) => i.h === h.id && i.durum === "planli");
}

// ───────── Yazı ─────────
/** Platformun istediği biçimde gönderi: yazı, kapak anı, yapay zekâ beyanı, ilk yorum. */
export function gonderi(platform, meta) {
  const temiz = (x) => String(x || "").replace(/[<>]/g, "");
  const { sinir } = PLATFORMLAR[platform];
  const yapay = yapayMi(meta);
  const beyan = !yapay ? "" : SURUMLER[meta.dil] ? `\n\n${SURUMLER[meta.dil].beyan[meta.gercekci ? 0 : 1]}` : `\n\nBu ${meta.gercekci ? "video" : "animasyon"} yapay zekâ ile üretildi.`;
  const kapakli = ["tiktok", "instagram"].includes(platform) && meta.kapak_an >= 0;
  const alan = {
    tiktok: () => ({ isAiGenerated: yapay }),
    instagram: () => ({ type: "reel", shouldShareToFeed: true, isAiGenerated: yapay, ...(meta.ilk_yorum ? { firstComment: kisa(meta.ilk_yorum, 300) } : {}) }),
    youtube: () => ({ title: kisa(temiz(meta.baslik), 95), categoryId: "24", privacy: "public", madeForKids: false, isAiGenerated: yapay && Boolean(meta.gercekci), type: meta.dikey && meta.sure <= 180 ? "short" : "regularVideo" }),
    facebook: () => ({ type: meta.dikey && meta.sure <= 90 ? "reel" : "post" }),
    twitter: () => ({ isAiGenerated: yapay }),
  }[platform];
  const kendi = meta.yazilar?.[platform]; // sosyal_yazi.js; yoksa ortak yazı
  return {
    text: platform === "youtube" ? temiz(hazirYazi({ ...meta, baslik: `${meta.aciklama || meta.baslik}${beyan}`, aciklama: "" }, sinir)) : hazirYazi(kendi ? { ...meta, baslik: kendi.yazi, aciklama: "", etiketler: kendi.etiketler } : meta, sinir),
    aiAssisted: yapay,
    video: kapakli ? { metadata: { thumbnailOffset: Math.round(meta.kapak_an * 1000) } } : {},
    ...(alan ? { metadata: { [platform]: alan() } } : {}),
  };
}

// ───────── İş açma ─────────
/** Düşen işi yeniden yola sokar. Susan işin (suskun) gönderisi platformda durur: yeniden kurulmaz, yalnız durumu sorulur. */
const dirilt = (i) => Object.assign(i, { yolda: 0, durum: i.suskun ? "gonderildi" : "planli", ts: Math.max(i.ts, Date.now()), deneme: 0, sonra: 0, hata: "", anahtar: false, suskun: false });

/** Videoya seçilen hesaplar için iş açar; biten ya da duran işi yeniden başlatır, süreni bırakır. enErken: o andan önce gitmez. */
async function isAc(o, v, hesaplar, durum, hemen = false, enErken = 0) {
  if (!hesaplar.length) return;
  const dolu = durum === "planli" && !hemen ? await siraDolu(o, v, hesaplar) : () => false;
  const isler = await isHepsi(o, v);
  for (const h of hesaplar) {
    const eski = isler.find((i) => i.v === v && i.h === h.id);
    if (eski && (["gonderildi", "yayinda"].includes(eski.durum) || (eski.durum === "planli" && !hemen) || eski.yolda || (eski.kilit || 0) > Date.now() - KILIT_MS)) continue;
    if (eski?.suskun) {
      dirilt(eski);
      continue;
    }
    if (eski) isler.splice(isler.indexOf(eski), 1);
    if (dolu(h, isler)) {
      isler.push({ id: `${v}.${h.id}`, v, h: h.id, durum: "iptal", ts: 0, deneme: 0, dolu: true });
      continue;
    }
    // Kopyası Buffer'a ulaşmış iş yeniden denenirken video ikinci kez yüklenmez.
    isler.push({ id: `${v}.${h.id}`, v, h: h.id, durum, ts: durum === "planli" ? (hemen ? Date.now() : vakti(h, isler, Math.max(Date.now(), enErken))) : 0, deneme: 0, ...(hemen && { elle: true }), ...(eski ? { medya: eski.medya, hazir: eski.hazir, org: eski.org, sha: eski.sha, verildi: eski.verildi, kuruluyor: eski.kuruluyor, yazi: eski.yazi, oturum: eski.oturum } : {}) });
  }
  await isYaz(o, isler);
}

const ytKaydi = async (o, meta) => (meta?.youtube ? (await oku(o, "uretim_gecmis", [])).find((k) => k.videoId === meta.youtube) : null);
/**
 * Video YouTube'da gizli duruyor ve onu yalnız Mert ya da onun verdiği saat açacak: ileri saat verildi, düzeltilmiş ikinci kopyadır ya da
 * gizlendi. bekle: podun işareti, bitiş haberi daha ulaşmadıysa ona bakılır.
 */
async function acilmayiBekler(o, meta, mod) {
  const k = await ytKaydi(o, meta);
  if (!k) return Boolean(meta.youtube) && meta.bekle === true;
  if (k.durum !== "onay") return ["gizli", "silindi"].includes(k.durum);
  return mod === "auto" || Boolean(k.takvim_disi) || Number((await oku(o, `is_yedek:${k.id}`))?.yayin_ani) > Date.now();
}

/** Podun bıraktığı yeni video. Açık hesap yoksa false: o zaman dosyası Telegram'a yollanır. */
export async function videoGeldi(o, v, meta) {
  const acik = (await hesapOku(o)).hesaplar.filter((h) => acikMi(h) && diliUyar(h, meta));
  if (!acik.length) return false;
  const mod = await o.a.yayinModu(o.env);
  // "manuel": Mert onaylamadan hiçbir yerde yayınlanmaz. "takvim": kendi günü olmayan hesap YouTube'daki saati bekler. Kapıda duran ya
  // da gününü bekleyen video hiçbir hesaba kendiliğinden gitmez. Telegram'da YouTube bağlantısı da gider: video açılmadan hiçbir modda çıkmaz.
  // YouTube'un almadığı video YouTube'u beklemez; Mert saat verdiyse öteki hesaplara o saatte gider.
  const durur = mod === "manuel" || (await kapidaMi(o, meta)) || (await acilmayiBekler(o, meta, mod));
  const bekler = (h) => durur || (meta.youtube && (h.platform === "telegram" || (mod === "takvim" && !h.plan)));
  const an = meta.youtube ? 0 : Number((await oku(o, `is_yedek:${meta.asil || v}`))?.yayin_ani) || 0;
  await isAc(o, v, acik.filter(bekler), "bekler");
  await isAc(o, v, acik.filter((h) => !bekler(h)), "planli", false, an);
  await yaziHazirla(o, v, meta, acik.map((h) => h.platform));
  await kartGonder(o, v);
  await sosyalIlerlet(o);
  return true;
}

/** YouTube'da herkese açılan videonun bekleyen işleri yola çıkar, silineninkiler kapanır. */
async function bekleyenleriSal(o) {
  const videolar = [...new Set((await isOku(o)).filter((i) => i.durum === "bekler").map((i) => i.v))];
  if (!videolar.length) return;
  const [gecmis, { hesaplar }] = await Promise.all([oku(o, "uretim_gecmis", []), hesapOku(o)]);
  for (const v of videolar) {
    const meta = await paylasMeta(o.env, v);
    const durum = meta ? gecmis.find((k) => k.videoId && k.videoId === meta.youtube)?.durum : "silindi";
    if (durum !== "yayinda" && durum !== "silindi") continue;
    const dolu = await siraDolu(o, v, hesaplar);
    const isler = await isOku(o);
    for (const i of isler.filter((x) => x.v === v && x.durum === "bekler")) {
      const h = hesaplar.find((x) => x.id === i.h);
      const girmez = Boolean(durum === "yayinda" && h && dolu(h, isler));
      Object.assign(i, durum === "yayinda" && h && !girmez ? { ts: vakti(h, isler), durum: "planli" } : { durum: "iptal", dolu: girmez || undefined });
    }
    await isYaz(o, isler);
    if (meta) await kartGonder(o, v);
  }
}

// ───────── Adımlar ─────────
async function yukle(o, is, hesap, anahtar) {
  const meta = await paylasMeta(o.env, is.v);
  if (!meta) throw new YuklemeHatasi(KOPYA_YOK, { kalici: true });
  if (!is.medya || is.sha !== meta.sha256) {
    // Aynı Buffer hesabındaki öteki işin yüklediği dosya ortaktır: video platform başına yeniden indirilmez.
    const ortak = (await isOku(o)).find((i) => i.v === is.v && i.org === hesap.org && i.sha === meta.sha256 && i.medya && i.hazir);
    const { id, hazir } = ortak ? { id: ortak.medya, hazir: true } : await videoyuVer(anahtar, hesap.org, await paylasAdresi(o.env, is.v), `${is.v}.mp4`);
    const medya = { medya: id, hazir, org: hesap.org, sha: meta.sha256, verildi: Date.now() };
    Object.assign(is, medya);
    await guncelle(o, is.id, medya);
    if (!hazir) return seyrek(is.verildi); // yükleme 20 saniye bekledi: hemen sormak bir istek harcar, yanıt aynı olurdu
  }
  if (!is.hazir) {
    try {
      if (!(await videoHazirMi(anahtar, hesap.org, is.medya))) {
        if (Date.now() - (is.verildi || 0) <= SUSKUN_MS) return seyrek(is.verildi);
        throw new YuklemeHatasi("Buffer videoyu iki saatte işleyemedi");
      }
    } catch (h) {
      if (h instanceof YuklemeHatasi && !h.anahtar && !h.bekle) await guncelle(o, is.id, { medya: null }); // okunamayan dosya yeniden yüklenir
      throw h;
    }
    await guncelle(o, is.id, { hazir: true });
  }
  // Kurulmuş olabilecek gönderinin yazısı değişmez: Buffer'da o yazıyla aranır.
  const { video, ...girdi } = gonderi(hesap.platform, is.kuruluyor ? meta : await yaziHazirla(o, is.v, meta, [hesap.platform]));
  // Önceki kurma isteği hata verdiyse de gönderi Buffer'da duruyor olabilir (kaybolan yanıt, HTTP 502): ikincisi kurulmadan önce bakılır.
  let g = is.kuruluyor ? await gonderiAra(anahtar, hesap.org, hesap.kanal, is.yazi, is.kuruluyor) : null;
  if (!g) {
    await guncelle(o, is.id, { kuruluyor: is.kuruluyor || Date.now(), yazi: girdi.text });
    const planli = is.ts > Date.now() + 90000;
    g = await gonderiKur(anahtar, { ...girdi, channelId: hesap.kanal, schedulingType: "automatic", mode: planli ? "customScheduled" : "shareNow", ...(planli ? { dueAt: new Date(is.ts).toISOString() } : {}), assets: [{ video: { id: is.medya, ...video } }] });
  }
  return { durum: "gonderildi", gonderi: g.id, kuruluyor: 0, yazi: "", deneme: 0, hata: "", ts: Math.max(is.ts, Date.now()) };
}

async function sor(is, anahtar) {
  const g = await gonderiOku(anahtar, is.gonderi);
  if (!g) return { durum: "iptal" };
  if (g.status === "sent") return { durum: "yayinda", link: g.externalLink || "", bitti: Date.now() };
  if (g.status === "error") throw new YuklemeHatasi(g.error?.message || "platform videoyu kabul etmedi", { red: true });
  // Gönderi hâlâ Buffer'da: yeniden kurulursa video iki kez çıkardı, "Yeniden Dene" yalnız durumunu sorar.
  if (Date.now() - is.ts > SUSKUN_MS) return { durum: "hata", suskun: true, hata: "Buffer iki saattir yayınlamadı, hesabın sırası Buffer'da durdurulmuş olabilir" };
  return seyrek(is.ts);
}

/** YouTube kanalının geçerli jetonu: ana kanalınki botun kendi izninden, ek kanalınki kayıtlı izninden. */
export async function kanalOturumu(o, hesap) {
  if (hesap.ana_kanal) {
    const token = await o.a.ytAccessToken(o.env);
    if (!token) throw new YuklemeHatasi("YouTube bağlantısı kopmuş");
    return token;
  }
  const izin = await coz(o.env, hesap.gizli);
  if (!izin) throw new YuklemeHatasi("kanalın kayıtlı izni okunamadı, yeniden bağlanmalı", { anahtar: true });
  return kanalJetonu(o.env, izin);
}

/** Doğrudan bağlı YouTube kanalı: planlı video gizli yüklenir, saati gelince YouTube kendisi açar. */
async function kanalAdimi(o, is, hesap) {
  const meta = await paylasMeta(o.env, is.v);
  const token = await kanalOturumu(o, hesap);
  if (is.durum === "planli") {
    if (!meta) throw new YuklemeHatasi(KOPYA_YOK, { kalici: true });
    const g = gonderi("youtube", meta);
    const { title, categoryId } = g.metadata.youtube;
    const etiketler = (meta.etiketler || []).slice(0, 12);
    const govde = {
      snippet: { title, description: g.text, tags: etiketler, categoryId, defaultLanguage: meta.dil || "tr", defaultAudioLanguage: meta.dil || "tr" },
      status: { selfDeclaredMadeForKids: false, containsSyntheticMedia: g.metadata.youtube.isAiGenerated, ...(is.ts > Date.now() + 3 * DAKIKA ? { privacyStatus: "private", publishAt: new Date(is.ts).toISOString() } : { privacyStatus: "public" }) },
    };
    const oturum = is.sha === meta.sha256 ? is.oturum : null;
    const video = await kanalaYukle(o.env, token, is.v, meta, govde, oturum, (adres) => guncelle(o, is.id, { oturum: adres, sha: meta.sha256 }));
    return { durum: "gonderildi", gonderi: video, oturum: null, deneme: 0, hata: "", ts: Math.max(is.ts, Date.now()) };
  }
  const v = await kanaldaSor(token, is.gonderi);
  if (!v) return { durum: "iptal" };
  if (v.red) throw new YuklemeHatasi(`YouTube videoyu geri çevirdi (${v.red})`, { red: true });
  if (!v.islendi && Date.now() - is.ts < SUSKUN_MS) return {}; // kapak işlenen videoya takılır
  if (v.gizlilik !== "public") return Date.now() - is.ts < SUSKUN_MS ? {} : { durum: "hata", suskun: true, hata: "video kanalda gizli kaldı, YouTube Studio'dan bak" };
  return { durum: "yayinda", ...(await kanaldaBitir(o.env, token, is.gonderi, is.v, meta || {})), bitti: Date.now() };
}

/** Telegram kanalı ya da grubu. Telegram gideni sordurmaz: yanıtı kaybolan gönderi kendiliğinden yinelenmez (yolda), Mert bakıp karar verir. */
async function telegramAdimi(o, is, hesap) {
  if (is.ts > Date.now() + DAKIKA) return { sonra: is.ts }; // Buffer gibi ileri saate bırakılamaz
  const [meta, isler, { hesaplar }] = await Promise.all([paylasMeta(o.env, is.v), isHepsi(o, is.v), hesapOku(o)]);
  if (!meta) throw new YuklemeHatasi(KOPYA_YOK, { kalici: true });
  const k = await ytKaydi(o, meta);
  // İngilizce sürümün ve Mert'in kendi videosunun adresi, yüklendiği kanaldadır.
  const kendi = isler.find((i) => i.v === is.v && i.durum === "yayinda" && i.link && (i.h === ANA_KANAL.id || hesaplar.find((h) => h.id === i.h)?.platform === "youtube"));
  const youtube = !meta.dil && k?.durum === "yayinda" ? izlemeAdresi(k.videoId, k.tur) : kendi?.link || "";
  await guncelle(o, is.id, { yolda: Date.now() });
  const r = is.yolda ? { belirsiz: true, hata: new YuklemeHatasi("gönderirken bot kesildi, video gitmiş olabilir. Orada görmüyorsan Yeniden Dene'ye bas", { kalici: true }) } : await kanalaKoy(o, hesap, is.v, meta, youtube);
  if (!r.belirsiz) await guncelle(o, is.id, { yolda: 0 });
  if (r.link !== undefined) return { durum: "yayinda", link: r.link, hata: "", bitti: Date.now() };
  if (r.tasindi || r.yazamiyor) {
    const kayit = await hesapOku(o, true);
    const h = kayit.hesaplar.find((x) => x.id === hesap.id);
    if (h) await hesapYaz(o, (Object.assign(h, r.tasindi ? { kanal: r.tasindi } : { kopuk: true, gonderemedi: true, neden: "bot orada paylaşamıyor, çıkarılmış ya da izni alınmış" }), kayit));
  }
  throw r.hata || new YuklemeHatasi("bot orada paylaşamıyor, çıkarılmış ya da izni alınmış", { anahtar: true });
}

async function adim(o, is) {
  const { baglantilar, hesaplar } = await hesapOku(o);
  const hesap = hesapBul(hesaplar, is.h);
  if (!hesap) return { durum: "iptal", suskun: is.durum === "gonderildi" }; // gönderisi platformda durur: hesap yeniden bağlanınca ikincisi kurulmaz
  const meta = is.durum === "planli" && (await paylasMeta(o.env, is.v));
  if (meta && !diliUyar(hesap, meta)) return { durum: "iptal" }; // hesabın dili video sıradayken değişti
  // Sırasını beklerken Mert YouTube'da gizledi ya da sildi: kendisi paylaş demedikçe öteki hesaplara da gitmez.
  if (meta && !is.elle && !is.kuruluyor && !is.oturum) {
    const durum = (await ytKaydi(o, meta))?.durum;
    if (durum === "silindi") return { durum: "iptal" };
    if (durum === "gizli" || (durum === "onay" && hesap.platform === "telegram")) return { durum: "bekler" };
  }
  try {
    if (hesap.platform === "telegram") return await telegramAdimi(o, is, hesap);
    if (hesap.gizli || hesap.ana_kanal) return await kanalAdimi(o, is, hesap);
    const anahtar = await coz(o.env, baglantilar.find((b) => b.id === hesap.b)?.gizli);
    if (!anahtar) throw new YuklemeHatasi("Buffer anahtarı okunamadı", { anahtar: true });
    return is.durum === "planli" ? await yukle(o, is, hesap, anahtar) : await sor(is, anahtar);
  } catch (h) {
    await hataYaz(o.env, h); // yalnız kod hatası deftere girer, hesabın ve ağın sorunu Mert'in kartında görünür
    // Dolan istek hakkı videonun kusuru değildir, deneme sayılmaz: hak aylıksa yenilenmesi günler sürer, sıradaki videolar düşerdi.
    if (h.kota) return { hata: hataYazisi(h), sonra: Date.now() + Math.max(h.bekle * 1000, 2 * DAKIKA), kota: h.bekle };
    const kuruldu = is.durum === "gonderildi" && !h.red; // durumu okunamadı ama gönderi duruyor: yeniden kurulursa video iki kez çıkar
    if (kuruldu && h.yok) return { durum: "iptal" };
    const deneme = is.deneme + 1;
    // Buffer sağlam anahtarı da bir an tanımayabilir: Mert'ten yenisini istemeden önce iki tur daha denenir.
    const kesin = h.kalici && !(h.anahtar && hesap.b && deneme < ANAHTAR_DENEME);
    if (kesin || deneme >= EN_COK_DENEME) return { durum: "hata", hata: hataYazisi(h), anahtar: Boolean(h.anahtar), suskun: kuruldu };
    return { deneme, hata: hataYazisi(h), sonra: Date.now() + Math.max((h.bekle || 0) * 1000, 2 ** deneme * DAKIKA) };
  }
}

/** Vakti gelen işleri birer adım ilerletir, kaç iş yürüttüğünü döner. Bir işi aynı anda tek yer yürütür. */
export async function sosyalIlerlet(o) {
  await bekleyenleriSal(o);
  const simdi = Date.now();
  const hazir = (i) => (i.sonra || 0) <= simdi && (i.kilit || 0) < simdi - KILIT_MS && ((i.durum === "planli" && i.ts <= simdi + ONCE_MS) || (i.durum === "gonderildi" && i.ts <= simdi - DAKIKA));
  const adaylar = (await isOku(o)).filter(hazir).sort((a, b) => a.ts - b.ts).slice(0, TUR_ISI);
  let dolan = 0;
  for (const aday of adaylar) {
    const is = (await isOku(o)).find((i) => i.id === aday.id);
    if (!is || !hazir(is)) continue;
    await guncelle(o, is.id, { kilit: Date.now() });
    const { kota = 0, ...sonuc } = await adim(o, { ...is });
    dolan = Math.max(dolan, kota);
    const eski = is.durum;
    const yeni = await guncelle(o, is.id, { ...sonuc, kilit: 0 });
    if (!yeni) continue;
    if (yeni.durum === "hata") await hataBildir(o, yeni);
    if (yeni.durum !== eski) await kartGonder(o, is.v);
  }
  if (dolan >= KOTA_HABERI_SN) await kotaBildir(o, dolan);
  return adaylar.length;
}

/** Buffer'ın günlük ya da aylık istek hakkı doldu: yüklemeler saatlerce ya da günlerce bekler. Hak yenilenene kadar bir kez haber verilir. */
async function kotaBildir(o, sn) {
  if (await o.env.CHAT_MEMORY.get("sosyal_kota")) return;
  await o.env.CHAT_MEMORY.put("sosyal_kota", "1", { expirationTtl: Math.ceil(sn) });
  await ciz(
    { ...o, messageId: null },
    ["⏳ <b>BUFFER'IN İSTEK HAKKI DOLDU</b>", `Buffer'dan giden videolar (TikTok, Instagram) bekliyor, hak yenilenince kendiliğinden gider: <b>${gunluSaat(Date.now() + sn * 1000)}</b>`, "Hiçbir video düşmedi, yapman gereken bir şey yok."],
    [[dugme("📲 Sosyal Medya", "+/sosyal")]]
  );
}

// ───────── Kart ─────────
const DURUM_YAZISI = {
  bekler: (i, olcum, meta) => (meta?.youtube ? "🔔 YouTube'da yayınlanınca gider" : "🔔 Şimdi Paylaş dersen gider"),
  planli: (i) => (i.ts > Date.now() ? `🗓 ${gunluSaat(i.ts)}` : i.hata ? `⏳ yeniden denenecek (${e(kisa(i.hata, 80))})` : "⏳ yükleniyor"),
  gonderildi: (i) => (i.ts > Date.now() ? `🗓 ${gunluSaat(i.ts)}` : "⏳ yayınlanıyor"),
  yayinda: (i, olcum) => `✅ yayında${olcum ? ` • 👁 ${Math.round(olcum.izlenme).toLocaleString("tr-TR")}` : ""}${i.eksik ? ` • ${i.eksik} eklenemedi` : ""}`,
  hata: (i) => `⚠️ ${e(kisa(i.hata || "yüklenemedi", 160))}`,
  iptal: (i) => (i.dolu ? "⚪ hesabın sırası dolu, bu video girmedi" : "⚪ paylaşılmadı"),
};

/** Bir videonun bütün hesaplardaki durumu ve yapılabilecekler. */
async function videoKarti(o, v, not) {
  const [meta, isler, { hesaplar }, olcum] = await Promise.all([paylasMeta(o.env, v), isHepsi(o, v), hesapOku(o), olcumOku(o)]);
  const satirlar = hesaplari(hesaplar, meta).map((h) => ({ h, i: isler.find((x) => x.v === v && x.h === h.id) })).filter(({ h, i }) => i || (!engeli(h) && diliUyar(h, meta)));
  const var_ = (...d) => satirlar.some(({ i }) => i && d.includes(i.durum));
  const alabilir = meta?.baslik ? satirlar.filter(({ h, i }) => !engeli(h) && diliUyar(h, meta) && (!i || ["bekler", "iptal"].includes(i.durum) || (i.durum === "planli" && i.ts > Date.now()))) : [];
  const acik = alabilir.filter(({ h }) => h.acik).length;
  const tekler = alabilir.length > 1 || acik < alabilir.length ? alabilir.map(({ h }) => dugme(`${PLATFORMLAR[h.platform].simge} ${kisa(h.ad, 16)}`, `/sosyal paylas ${v} ${h.id}`)) : [];
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      `📲 <b>${e(kisa(meta?.baslik || "Video", 90))}</b>`,
      SURUMLER[meta?.dil] ? `${SURUMLER[meta.dil].bayrak} ${SURUMLER[meta.dil].ad} sürüm` : null,
      "",
      ...(satirlar.length ? satirlar.map(({ h, i }) => `${e(hesapAdi(h))}\n     ${i ? DURUM_YAZISI[i.durum](i, olcum.isler[i.id], meta) : "⚪ paylaşılmadı"}`) : ["Yükleme alabilecek hesap yok. Önce bir hesap bağla."]),
      meta ? null : "\nVideonun kopyası artık botta yok (30 gün saklanır).",
      meta && !meta.youtube && !meta.kendi ? "\n⚠️ YouTube bu videoyu almadı, nedeni bitiş mesajında yazıyor." : null,
      meta && !meta.baslik ? "\n✏️ Paylaşmadan önce başlığını ve açıklamasını yaz." : null,
      meta?.kendi && !yapayMi(meta) ? "\n🤖 Yapay zekâ ile üretildiyse aşağıdan \"evet\" yap." : null,
      satirlar.some(({ h }) => meta?.yazilar?.[h.platform]) ? "\n✍️ TikTok ve Instagram'a kendi kısa yazısı gider. Yazıyı Değiştir'de görürsün." : null,
      tekler.length ? "\nYalnız birinde paylaşmak için adına dokun." : null,
    ],
    [
      ...satirlar.filter(({ i }) => i?.link).map(({ h, i }) => [{ text: `▶️ Aç: ${kisa(hesapAdi(h), 40)}`, url: i.link }]),
      acik ? [dugme(acik > 1 ? "🚀 Hepsinde Şimdi Paylaş" : "🚀 Şimdi Paylaş", `/sosyal paylas ${v}`, "success")] : null,
      ...[0, 3, 6].map((n) => tekler.slice(n, n + 3)),
      var_("hata") && meta ? [dugme("🔁 Yeniden Dene", `/sosyal dene ${v}`, "primary")] : null,
      var_("bekler", "planli") ? [dugme("🚫 Paylaşma", `/sosyal iptal ${v}`)] : null,
      meta ? [dugme("✏️ Yazıyı Değiştir", `+/sosyal yazi ${v}`, meta.baslik ? undefined : "primary"), meta.kendi ? dugme(`🤖 Yapay Zekâ: ${yapayMi(meta) ? "evet" : "hayır"}`, `/sosyal yapay ${v}`) : dugme("📥 Dosyayı Gönder", `/sosyal dosya ${v}`)] : null,
      [dugme("⬅ Sosyal Medya", "/sosyal")],
    ]
  );
}

/** Videonun tek kartı vardır, durumu değiştikçe yerinde güncellenir; bir saatten eskiyse Mert görsün diye yenisi gönderilir. */
async function kartGonder(o, v, not = "") {
  const eski = await oku(o, `sosyal_kart:${v}`);
  const messageId = eski && Date.now() - eski.ts < 3600000 ? eski.m : null;
  let m = messageId;
  const tgCall = async (...x) => {
    const r = await o.a.tgCall(...x);
    if (x[1] === "sendMessage") m = r?.result?.message_id || null;
    return r;
  };
  await videoKarti({ ...o, messageId, a: { ...o.a, tgCall } }, v, not);
  if (m && m !== messageId) await kartYeri(o, v, m);
}
const kartYeri = (o, v, m) => o.env.CHAT_MEMORY.put(`sosyal_kart:${v}`, JSON.stringify({ m, ts: Date.now() }), { expirationTtl: 86400 });

/** Mert'in dokunduğu mesaj videonun kartı olur. */
export async function kartAc(o, v, not = "") {
  if (o.messageId) await kartYeri(o, v, o.messageId);
  else await o.env.CHAT_MEMORY.delete(`sosyal_kart:${v}`);
  await kartGonder(o, v, not);
}

async function hataBildir(o, is) {
  const hesap = hesapBul((await hesapOku(o)).hesaplar, is.h);
  const meta = await paylasMeta(o.env, is.v);
  await ciz(
    { ...o, messageId: null },
    [`⚠️ <b>${e(hesapAdi(hesap))}</b>: video yüklenemedi`, e(kisa(meta?.baslik || is.v, 90)), `Neden: ${e(kisa(is.hata, 200))}`],
    [
      is.anahtar ? [hesap.platform === "telegram" ? dugme("📢 Yeniden Bağla", "+/sosyal bagla telegram", "primary") : hesap.gizli ? dugme("🔑 Kanalı Yeniden Bağla", "+/sosyal bagla youtube", "primary") : dugme("🔑 Buffer Anahtarını Yenile", "+/sosyal anahtar", "primary")] : [dugme("🔁 Yeniden Dene", `+/sosyal dene ${is.v}`, "primary")],
      [meta ? dugme("📥 Dosyayı Gönder", `+/sosyal dosya ${is.v}`) : null, dugme("📲 Sosyal Medya", "+/sosyal")].filter(Boolean),
    ]
  );
}

// ───────── Düğmeler ─────────
/** Videoyu hemen paylaşır; `hesap` verilirse yalnız orada. */
export async function paylas(o, v, hesap = "") {
  const [{ hesaplar }, meta] = await Promise.all([hesapOku(o), paylasMeta(o.env, v)]);
  await isAc(o, v, hesaplari(hesaplar, meta).filter((h) => diliUyar(h, meta) && (hesap ? h.id === hesap && !engeli(h) : acikMi(h))), "planli", true);
}

export async function vazgec(o, v) {
  const isler = await isOku(o);
  for (const i of isler) if (i.v === v && ["bekler", "planli"].includes(i.durum)) i.durum = "iptal";
  await isYaz(o, isler);
}

/** Düşen işler yeniden sıraya girer. v boşsa bu hesapların anahtar yüzünden düşenleri: anahtar yenilenince kendiliğinden sürer. */
export async function yenidenDene(o, v = "", hesaplar = []) {
  const isler = await isOku(o);
  for (const i of isler) if (i.durum === "hata" && (v ? i.v === v : i.anahtar && hesaplar.some((h) => h.id === i.h))) dirilt(i);
  await isYaz(o, isler);
}
