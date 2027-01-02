/**
 * Sosyal medya hesapları (/sosyal, /hesaplar): bağlama, listeleme, açıp kapatma, gün ve saat seçme. Yükleme sosyal_yayin.js'te.
 *
 * TikTok ve Instagram Buffer üzerinden bağlanır (nedeni buffer.js'in başında): Mert'ten istenen tek bilgi Buffer anahtarıdır. Ek YouTube
 * kanalı Google izniyle, Telegram kanalı seçilerek (sosyal_telegram.js) doğrudan bağlanır. Bot ikisini de şifreleyip saklar (anahtar.js), yapıştırılan anahtarın mesajını siler.
 */
import { coz, kaliciNotu, kaliciTuslari, sifrele, youtubeBagla } from "./anahtar.js";
import { bufferHesaplari } from "./buffer.js";
import { ANA, ciz, dugme, e, gun, hataYazisi, ist, kanalOku, kisa, tarih } from "./panel.js";
import { dilSatirlari } from "./dil.js";
import { dosyayiYolla, metaYaz, paylasListe, paylasMeta, yapayMi } from "./paylas.js";
import { sayi } from "./sosyal_karne.js";
import { gunlukSonuc, sonucEkrani } from "./sosyal_sonuc.js";
import { dolguAyarla, dolguEkrani, dolguIlerlet } from "./sosyal_dolgu.js";
import { yaziIste, yaziYaniti } from "./sosyal_video.js";
import { anaKanalYaz, hesapAdi, PLATFORMLAR, SURUMLER } from "./sosyal_platform.js";
import { engeli, hesapOku, hesapYaz, isHepsi, kanalOturumu, kartAc, paylas, sosyalIlerlet, vazgec, yenidenDene } from "./sosyal_yayin.js";
import { iletilenKanal, kanalBilgisi, kanalIste, kanalSecildi, kanalVazgec } from "./sosyal_telegram.js";
import { gunluSaat, takvimSaatleri, TAKVIM_SAATLERI } from "./takvim.js";

const ISTEM = "🔑 Buffer anahtarını yapıştır";
const YOKLAMA_SAATI = 10; // İstanbul: haberleri gece gelmesin
const ISTEM_SN = 86400; // üyelik, e-posta onayı ve hesap bağlama araya girer
const GUNLER = [[1, "Pzt"], [2, "Sal"], [3, "Çar"], [4, "Per"], [5, "Cum"], [6, "Cmt"], [0, "Paz"]];
const HESAP_SAATLERI = Object.freeze([...new Set([...TAKVIM_SAATLERI, 23])]); // günde altı deneme videosu çıkar, altısına da yer olsun
const KANALLAR = "https://publish.buffer.com/settings/channels";
const ANAHTAR_SAYFASI = "https://publish.buffer.com/settings/api";
const git = (text, url) => ({ text, url });
const saatAdi = (s) => `${String(s).padStart(2, "0")}:00`;

const zamani = (h) => (h.plan ? `${GUNLER.filter(([g]) => h.plan.gunler.includes(g)).map(([, ad]) => ad).join(", ")} • ${h.plan.saatler.map(saatAdi).join(", ")}` : "YouTube ile birlikte");
const kanalAdresi = (id) => `https://www.youtube.com/channel/${id}`;
const profili = (h) => (h.gizli ? kanalAdresi(h.kanal) : h.link);
const baglantili = (yazi, adres) => (adres ? `<a href="${e(adres).replace(/"/g, "&quot;")}">${e(yazi)}</a>` : e(yazi));
const kanalSayilari = (k) => `👥 ${sayi(k.abone)} abone • 🎬 ${sayi(k.video)} video • 👁 ${sayi(k.izlenme)} izlenme`;
const durumu = (h) => (engeli(h) ? `⚠️ ${engeli(h)}` : h.acik ? `🟢 ${zamani(h)}` : "⚪ kapalı") + (h.dil ? ` • 🗣 ${SURUMLER[h.dil].ad}` : "");

/**
 * Botun asıl YouTube kanalı, ekran açılınca Google'a sorulur: izni kapanan kanal bağlı görünmesin.
 * kanal: okunamadıysa null. kapali: izin gitmiş, yeniden bağlanmalı.
 */
async function anaKanal(o) {
  const [{ token, kapali, biter, kalici }, kayitli] = await Promise.all([o.a.ytOturum(o.env), o.a.kvGet(o.env, "sosyal_ana", null, "json")]);
  const kanal = token ? await kanalOku(o, token).catch(() => null) : null;
  if (kanal && (kanal.id !== kayitli?.id || kanal.ad !== kayitli.ad)) await anaKanalYaz(o.env, kanal);
  const bilinen = kanal || (kapali ? null : kayitli);
  return {
    kanal, kapali, biter, kalici, adres: bilinen && kanalAdresi(bilinen.id), simge: kapali ? "⚠️" : kanal ? "🟢" : "🟡",
    ad: `▶️ YouTube • ${bilinen?.ad || "ana kanalın"}`,
    durum: kapali ? "⚠️ bağlı değil, izni kapanmış" : kanal ? `🟢 ana kanal, bot doğrudan yükler • 👥 ${sayi(kanal.abone)} abone` : "🟡 ana kanal, YouTube şu an yanıt vermedi",
  };
}

// ───────── Ekranlar ─────────
async function anaEkran(o, not = "") {
  const [{ baglantilar, hesaplar }, ana] = await Promise.all([hesapOku(o), anaKanal(o)]);
  const bozuk = baglantilar.some((b) => b.bozuk);
  const eksik = [...Object.keys(TARIF), "telegram"].filter((p) => !hesaplar.some((h) => h.platform === p));
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "📲 <b>SOSYAL MEDYA</b>",
      "Biten video, açık hesaplara başlığı, açıklaması, etiketleri ve kapağıyla kendiliğinden yüklenir.",
      "",
      `👥 <b>Bağlı hesapların (${hesaplar.filter((h) => !h.ana).length + (ana.kapali ? 0 : 1)})</b>`,
      `${baglantili(ana.ad, ana.adres)}\n     ${ana.durum}`,
      ...hesaplar.map((h) => `${baglantili(hesapAdi(h), profili(h))}\n     ${durumu(h)}`),
      ...eksik.map((p) => `${PLATFORMLAR[p].simge} ${PLATFORMLAR[p].ad}\n     ⚪ bağlı değil`),
      bozuk ? "\n⚠️ Buffer anahtarının süresi dolmuş ya da silinmiş, yenilenene kadar bu hesaplara yükleme durur. Hesaplarını yeniden bağlaman gerekmez, yalnız anahtar yenilenir." : null,
      hesaplar.length ? "\nAyrıntısı, açıp kapatmak, gün ve saat seçmek için aşağıdan hesaba dokun." : "\nTikTok ve Instagram'ı bir kez bağlaman yeterli, gerisini bot yapar. Bağlayınca eski videoların da günde bir tane yüklenebilir.",
    ],
    [
      bozuk ? [dugme("🔑 Buffer Anahtarını Yenile", "+/sosyal anahtar", "primary")] : null,
      [dugme(`${ana.simge} ${kisa(ana.ad, 40)}`, "/sosyal hesap ana")],
      ...hesaplar.map((h) => [dugme(`${!engeli(h) && h.acik ? "🟢" : engeli(h) ? "⚠️" : "⚪"} ${kisa(hesapAdi(h), 40)}`, `/sosyal hesap ${h.id}`)]),
      [dugme("➕ Hesap Bağla", "/sosyal bagla", hesaplar.length ? undefined : "success"), dugme("🎬 Videolar", "/sosyal videolar")],
      [hesaplar.length ? dugme("📊 Sonuçlar", "/sosyal sonuc") : null, ANA].filter(Boolean),
    ]
  );
}

const TARIF = {
  tiktok: ["TikTok'a giriş yap ve sorduğu izinlerin hepsini kabul et.", "Neden Buffer: TikTok kendi sistemine doğrudan bağlanan kişisel botların videosunu <b>yalnız gizli</b> yayınlar. Buffer, TikTok'un onayladığı bir aracıdır; videon herkese açık çıkar."],
  instagram: ["Instagram'a giriş yap. Hesabın <b>profesyonel</b> olmalı (İşletme ya da İçerik üretici, ücretsiz): Instagram uygulamasında Ayarlar → Hesap türü ve araçlar → Profesyonel hesaba geç.", "Instagram, kişisel hesaplara dışarıdan otomatik yüklemeye izin vermez."],
};

const UYELIK = "Buffer'a ücretsiz üye ol, gelen e-postadaki bağlantıyla adresini onayla. Kart istemez.";
const ANAHTAR_ALMA = "Anahtar sayfasında <b>+ New Key</b>'e bas, süreyi <b>1 year</b> yap (Buffer 30 gün yazar, öyle kalırsa ayda bir yeniden istenir), kutuların hepsi işaretli kalsın. Çıkan anahtarı kopyala.";
const baglanir = (platform) => `Hesaplar sayfasında <b>${PLATFORMLAR[platform].ad}</b>'ı seçip <b>Connect</b>'e bas. ${TARIF[platform][0]}`;
/** Bağlamanın adımları, ekran görüntüsü yardımı için. Platform verilmezse ikisi de yazılır. */
export const baglamaAdimlari = (platform) => [UYELIK, ...(platform ? [platform] : Object.keys(TARIF)).map(baglanir), ANAHTAR_ALMA, "Anahtarı botun Sosyal Medya ekranından açılan yere yapıştır."];

/** Bundan sonra yazılan anahtar, düğmeye basılmadan ve yanıtlanmadan gelse de tanınır: sohbete, yapay zekâya düşmez. */
const anahtarBekle = (o) => o.env.CHAT_MEMORY.put("sosyal_istem", "1", { expirationTtl: ISTEM_SN });

async function baglaEkrani(o, platform) {
  if (platform === "youtube") return youtubeBagla(o, true);
  if (platform === "telegram") return kanalIste(o);
  const { baglantilar } = await hesapOku(o);
  if (!TARIF[platform]) {
    return ciz(o, ["➕ <b>HESAP BAĞLA</b>", "", "Hangisini bağlayalım?"], [
      [dugme("🎵 TikTok", "/sosyal bagla tiktok"), dugme("📸 Instagram", "/sosyal bagla instagram")],
      [dugme("▶️ Başka YouTube Kanalı", "/sosyal bagla youtube")],
      [dugme("📢 Telegram Kanalı ya da Grubu", "/sosyal bagla telegram")],
      [dugme("⬅ Geri", "/sosyal"), ANA],
    ]);
  }
  const neden = TARIF[platform][1];
  if (!baglantilar.length) await anahtarBekle(o);
  const { ad } = PLATFORMLAR[platform];
  const hesapla = baglanir(platform);
  const adimlar = baglantilar.length
    ? [hesapla, "Buraya dönüp <b>Bağladım, Bul</b>'a bas."]
    : [
        UYELIK,
        hesapla,
        ANAHTAR_ALMA,
        "Buraya dönüp <b>Anahtarı Yapıştır</b>'a bas.",
      ];
  await ciz(
    o,
    [`🔑 <b>${ad.toUpperCase()} BAĞLA</b>`, "", ...adimlar.map((a, i) => `<b>${i + 1}.</b> ${a}`), "", `<i>${neden}</i>`],
    [
      baglantilar.length ? null : [git("1️⃣ Buffer'a Üye Ol", "https://login.buffer.com/signup")],
      [git(baglantilar.length ? "1️⃣ Hesaplar Sayfası" : "2️⃣ Hesaplar Sayfası", KANALLAR), baglantilar.length ? null : git("3️⃣ Anahtar Sayfası", ANAHTAR_SAYFASI)].filter(Boolean),
      [baglantilar.length ? dugme("🔄 Bağladım, Bul", "/sosyal yenile", "success") : dugme("🔑 Anahtarı Yapıştır", "+/sosyal anahtar", "success")],
      [dugme("⬅ Geri", "/sosyal bagla"), ANA],
    ]
  );
}

async function anahtarIste(o) {
  await anahtarBekle(o);
  await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    parse_mode: "HTML",
    link_preview_options: { is_disabled: true },
    text: `${ISTEM}\n${ANAHTAR_ALMA.replace("Anahtar sayfasında", `<a href="${ANAHTAR_SAYFASI}">Anahtar sayfasında</a>`)} Sonra buraya gönder: denerim, çalışıyorsa şifreleyip saklarım ve mesajını silerim.`,
    reply_markup: { force_reply: true, input_field_placeholder: "Buffer anahtarı" },
  });
}

const izinSonu = (ts) => (ts > Date.now() ? `\n${kaliciNotu(ts)}` : null);

async function anaKanalEkrani(o) {
  const ana = await anaKanal(o);
  await ciz(
    o,
    [
      `<b>${e(ana.ad)}</b>`,
      ana.kanal ? "🟢 ana kanal, ürettiğin videolar önce buraya yüklenir" : ana.durum,
      ana.kanal ? kanalSayilari(ana.kanal) : ana.kapali ? "\nYeniden bağlanana kadar videolar üretilir ama kanala yüklenemez." : "\nBiraz sonra yeniden aç.",
      ana.kalici ? `\n${kaliciNotu()}` : izinSonu(ana.biter),
    ],
    [
      ana.biter ? kaliciTuslari(o.env, "+/youtube_bagla") : null,
      ana.kapali ? [dugme("🔑 YouTube'u Bağla", "+/youtube_bagla", "primary")] : [ana.adres ? git("🔗 Kanalı Aç", ana.adres) : null, dugme("📺 Videolarım", "/videolar")].filter(Boolean),
      ana.kapali ? null : [dugme("🔁 Ana Kanalı Değiştir", "+/youtube_bagla")],
      [dugme("⬅ Geri", "/sosyal"), ANA],
    ]
  );
}

async function hesapEkrani(o, id, not = "") {
  if (id === "ana") return anaKanalEkrani(o);
  const h = (await hesapOku(o)).hesaplar.find((x) => x.id === id);
  if (!h) return anaEkran(o, "Bu hesap artık bağlı değil.");
  const [isler, kanal] = await Promise.all([isHepsi(o), h.gizli ? kanalOturumu(o, h).then((token) => kanalOku(o, token)).catch(() => null) : null]);
  const yuklenen = isler.filter((i) => i.h === id && i.durum === "yayinda");
  const adres = profili(h);
  const engel = engeli(h);
  const eskiler = await dolguEkrani(o, h, isler);
  const { gunler = [], saatler = [] } = h.plan || {};
  const sirada = h.plan ? isler.filter((i) => i.h === id && i.durum === "planli" && i.ts > Date.now()) : [];
  const girmeyen = h.plan ? isler.filter((i) => i.h === id && i.dolu && i.son > Date.now() - 7 * 86400000).length : 0;
  const gunDugmesi = ([g, ad]) => dugme(`${gunler.includes(g) ? "✅" : ""}${ad}`, `/sosyal gun ${id} ${g}`);
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      `<b>${e(hesapAdi(h))}</b>`,
      h.kullanici && h.kullanici !== h.ad ? `@${e(h.kullanici)}` : null,
      durumu(h),
      kanal ? kanalSayilari(kanal) : h.uye ? `👥 ${sayi(h.uye)} ${h.grup ? "üye" : "abone"}` : null,
      h.ana ? null : yuklenen.length ? `📤 Bottan son yükleme: ${tarih(Math.max(...yuklenen.map((i) => i.bitti || i.ts)))}` : "📤 Bottan henüz video yüklenmedi",
      engel ? null : izinSonu(h.biter),
      h.kisisel ? "\nInstagram uygulamasında Ayarlar → Hesap türü ve araçlar → Profesyonel hesaba geç (ücretsiz). Sonra Buffer'da hesabı yeniden bağla ve Yenile'ye bas." : null,
      engel ? null : "",
      engel ? null : h.plan ? "Videolar sırayla bu gün ve saatlere konur, her saate bir video." : "Video YouTube'da yayınlanınca, en geç 15 dakika içinde buraya da yüklenir.",
      !engel && sirada.length ? `🗓 Sırada ${sirada.length} video var, sonuncusu: ${gunluSaat(Math.max(...sirada.map((i) => i.ts)))}` : null,
      !engel && girmeyen ? `⚠️ Seçtiğin saatler yetmiyor: sıra dolduğu için son 7 günde ${girmeyen} video bu hesaba gitmedi. Saat ekle ya da YouTube ile Birlikte'ye dokun.` : null,
      !engel && h.platform === "telegram" ? "Başlığı, açıklaması ve YouTube düğmesiyle gider. YouTube'da herkese açılmamış video gitmez." : null,
      ...(!engel && h.dil ? await dilSatirlari(o, h.dil) : []),
      eskiler.satir,
    ],
    [
      !engel && h.biter > Date.now() ? kaliciTuslari(o.env, "/sosyal bagla youtube") : null,
      adres ? [git("🔗 Profili Aç", adres)] : null,
      engel ? (h.ana ? null : h.platform === "telegram" ? [dugme("🔄 Yeniden Dene", `/sosyal kanal ${h.kanal}`), dugme("📢 Yeniden Bağla", "/sosyal bagla telegram", "primary")] : h.gizli ? [dugme("🔑 Kanalı Yeniden Bağla", "/sosyal bagla youtube", "primary")] : [git("🔧 Buffer'da Düzelt", KANALLAR), dugme("🔄 Yenile", "/sosyal yenile")]) : [h.acik ? dugme("⏸ Kapat", `/sosyal ac ${id} 0`) : dugme("▶️ Aç", `/sosyal ac ${id} 1`, "success")],
      ...(engel
        ? []
        : [
            [dugme(`${h.plan ? "" : "✅ "}YouTube ile Birlikte`, `/sosyal plan ${id} 0`), dugme(`${h.plan ? "✅ " : ""}Gün ve Saat Seç`, `/sosyal plan ${id} 1`)],
            ...(h.plan ? [GUNLER.slice(0, 4).map(gunDugmesi), GUNLER.slice(4).map(gunDugmesi), HESAP_SAATLERI.map((s) => dugme(`${saatler.includes(s) ? "✅" : ""}${saatAdi(s)}`, `/sosyal saat ${id} ${s}`))] : []),
            ...[["tr", "en"], ["es", "de"]].map((cift) => cift.map((d) => dugme(`${(h.dil || "tr") === d ? "✅ " : ""}🗣 ${SURUMLER[d]?.ad || "Türkçe"}`, `/sosyal dil ${id} ${d}`))),
          ]),
      eskiler.tus,
      [dugme("🗑 Bağlantıyı Kaldır", `/sosyal kaldir ${(!h.yok && h.b) || h.id}`), dugme("⬅ Geri", "/sosyal")],
    ]
  );
}

async function videolarEkrani(o) {
  const [liste, isler] = await Promise.all([paylasListe(o.env), isHepsi(o)]);
  const metalar = (await Promise.all(liste.slice(0, 8).map(async (k) => ({ id: k.id, meta: await paylasMeta(o.env, k.id) })))).filter((x) => x.meta);
  const ozet = (v) => {
    const say = (...d) => isler.filter((i) => i.v === v && d.includes(i.durum)).length;
    return [[say("yayinda"), "yayında"], [say("bekler", "planli", "gonderildi"), "sırada"], [say("hata"), "yüklenemedi"]].filter(([n]) => n).map(([n, ad]) => `${n} hesapta ${ad}`).join(", ") || "paylaşılmadı";
  };
  await ciz(
    o,
    ["🎬 <b>VİDEOLAR</b>", "Son videoların dosyası botta 30 gün durur; istediğini şimdi paylaşabilir ya da dosyasını alabilirsin. Kendi videonu paylaşmak için bota gönder (en çok 20 MB).", "", ...(metalar.length ? metalar.map(({ id, meta }, i) => `<b>${i + 1}.</b> ${meta.dil ? `${SURUMLER[meta.dil].bayrak} ` : ""}${e(kisa(meta.baslik, 80))}\n     ${ozet(id)}`) : ["Henüz video yok. Üretilen videolar burada görünür."])],
    [...[0, 4].map((n) => metalar.slice(n, n + 4).map(({ id }, i) => dugme(`${n + i + 1}`, `/sosyal video ${id}`))), [dugme("⬅ Sosyal Medya", "/sosyal"), ANA]]
  );
}

// ───────── Bağlama ─────────
const numara = (kimlikler, on) => `${on}${Math.max(0, ...kimlikler.map((id) => Number(id.slice(on.length)))) + 1}`;
const hesapNo = ({ kimlikler }, kanal) => (kimlikler[kanal] ||= numara(Object.values(kimlikler), "h"));
/** Yeni hesap bağlandı ve botta video duruyorsa eskilerin de yüklenebileceği söylenir. */
const eskiNotu = async (o) => ((await paylasListe(o.env)).length ? "\n⏪ Eski videolarını da yüklemek için aşağıdan hesaba dokun." : "");

/** Art arda bu kadar olumsuz yoklamadan önce Buffer bağlantısı ya da hesabı kopmuş sayılmaz: tek yanıt yüzünden Mert'ten bir şey istenmez. */
const KOPMA = 2;
// gonderemedi: Telegram videoyu geri çevirdi ama kanal sağlam görünüyor. Saatte bir denense video her seferinde yeniden düşerdi, günde bir bakılır.
const kopukMu = (x) => Boolean(x.bozuk || (x.kopuk && !x.gonderemedi));
const suphelimi = (x) => kopukMu(x) || Boolean(x.ret || x.yok);

/**
 * Buffer'daki hesapları kayda geçirir; tanınan hesabın açık/kapalı durumu, dili ve planı korunur. Buffer'da görünmeyen hesap silinmez,
 * orada yeniden eklenince (yeni kimlikle gelir) ya da başka Buffer üyeliğinden bağlanınca ayarlarıyla geri döner.
 */
async function hesaplariYaz(o, baglanti, kanallar) {
  const token = await o.a.ytAccessToken(o.env).catch(() => null);
  const anaKanal = kanallar.some((k) => k.service === "youtube") && token ? (await kanalOku(o, token).catch(() => null))?.ad : null;
  const kayit = await hesapOku(o, true);
  const once = JSON.stringify(kayit);
  const b = kayit.baglantilar.find((x) => x.sahip === baglanti.sahip) || { id: numara(kayit.baglantilar.map((x) => x.id), "b"), sahip: baglanti.sahip };
  const duzeldi = b.bozuk;
  Object.assign(b, baglanti, { bozuk: false, ret: 0 });
  const bozuklar = new Set(kayit.baglantilar.filter((x) => x.bozuk).map((x) => x.id));
  const ayniHesap = (h, k) => h.b && h.platform === k.service && (h.servis ? h.servis === k.serviceId : h.kullanici === k.name) && (h.b === b.id || bozuklar.has(h.b)) && !kanallar.some((x) => x.id === h.kanal);
  const yeniler = [];
  for (const k of kanallar.filter((x) => PLATFORMLAR[x.service])) {
    const eski = kayit.hesaplar.find((h) => h.kanal === k.id) || kayit.hesaplar.find((h) => ayniHesap(h, k));
    if (eski) kayit.kimlikler[k.id] = eski.id;
    const h = { ...eski, id: hesapNo(kayit, k.id), b: b.id, org: k.org, kanal: k.id, servis: k.serviceId, yok: 0, platform: k.service, ad: kisa(k.displayName || k.name, 40), kullanici: k.name, link: /^https:/.test(k.externalLink) ? k.externalLink : "", kopuk: k.isDisconnected, kilitli: k.isLocked, kisisel: k.service === "instagram" && k.type === "profile" };
    h.ana = h.platform === "youtube" && Boolean(anaKanal) && [k.displayName, k.name].includes(anaKanal);
    h.acik = eski ? eski.acik : !h.ana;
    yeniler.push(h);
  }
  // Aynı hesap iki Buffer anahtarıyla da görünebilir: iki kez yazılırsa video ona iki kez giderdi.
  const guncel = (h) => {
    const yok = Math.min((h.yok || 0) + 1, KOPMA);
    return yeniler.find((y) => y.id === h.id) || (h.b === b.id ? { ...h, yok, kopuk: yok >= KOPMA } : h);
  };
  const eskisi = (h) => kayit.hesaplar.find((x) => x.id === h.id);
  const hesaplar = [...kayit.hesaplar.map(guncel), ...yeniler.filter((h) => !eskisi(h))];
  const baglantilar = [...new Set([...kayit.baglantilar, b])].filter((x) => x === b || !x.bozuk || hesaplar.some((h) => h.b === x.id));
  const yazilacak = { ...kayit, baglantilar, hesaplar };
  if (JSON.stringify(yazilacak) !== once) await hesapYaz(o, yazilacak); // saatlik yoklama değişmeyen kaydı yeniden yazmaz
  return {
    yeni: yeniler.filter((h) => !eskisi(h)), hepsi: yeniler,
    bozulan: hesaplar.filter((h) => h.b === b.id && eskisi(h) && engeli(h) && !engeli(eskisi(h))),
    duzelen: yeniler.filter((h) => eskisi(h) && !engeli(h) && (duzeldi || eskisi(h).kopuk)),
  };
}

/** Tek hesabın alanlarını, yazmadan hemen önce yeniden okuyarak değiştirir. */
async function hesapGuncelle(o, id, degisen) {
  const kayit = await hesapOku(o, true);
  const h = kayit.hesaplar.find((x) => x.id === id);
  if (h) await hesapYaz(o, (Object.assign(h, degisen), kayit));
}

/**
 * Bağlantıları yeniden yoklar (bak: hangileri). Sağlam çıkan kopuk hesap kendiliğinden geri döner ve düşen yüklemeleri sürer.
 * Döner: eklenenler, sonradan bozulanlar, düzelenler, okunamayan bağlantının hatası; anahtar: Buffer anahtarı şimdi kopmuş sayıldı.
 */
async function yenile(o, bak = () => true) {
  const sonuc = { yeni: [], bozulan: [], duzelen: [], hata: null, anahtar: false };
  const { baglantilar, hesaplar } = await hesapOku(o);
  for (const h of hesaplar.filter((x) => x.gizli && bak(x))) {
    const kopuk = await kanalOturumu(o, h).then(() => false, (x) => (x.anahtar ? true : null));
    if (kopuk === null || kopuk === Boolean(h.kopuk)) continue; // ağ hatası bir şey söylemez
    await hesapGuncelle(o, h.id, { kopuk });
    sonuc[kopuk ? "bozulan" : "duzelen"].push(h);
  }
  for (const h of hesaplar.filter((x) => x.platform === "telegram" && bak(x))) {
    const bilgi = await kanalBilgisi(o, h.kanal);
    if (!bilgi) continue;
    if (Boolean(bilgi.neden) !== Boolean(h.kopuk)) sonuc[bilgi.neden ? "bozulan" : "duzelen"].push(h);
    await hesapGuncelle(o, h.id, { ...bilgi, kopuk: Boolean(bilgi.neden), gonderemedi: undefined });
  }
  for (const b of baglantilar.filter((x) => bak(x) || hesaplar.some((h) => h.b === x.id && bak(h)))) {
    try {
      const { sahip, kanallar } = await bufferHesaplari(await coz(o.env, b.gizli));
      const { yeni, bozulan, duzelen } = await hesaplariYaz(o, { sahip }, kanallar);
      sonuc.yeni.push(...yeni);
      sonuc.bozulan.push(...bozulan);
      sonuc.duzelen.push(...duzelen);
    } catch (h) {
      sonuc.hata = h;
      if (!h.anahtar || b.bozuk) continue;
      const kayit = await hesapOku(o, true);
      const kopan = kayit.baglantilar.find((x) => x.id === b.id);
      if (!kopan) continue;
      kopan.ret = (kopan.ret || 0) + 1;
      kopan.bozuk = sonuc.anahtar = kopan.ret >= KOPMA;
      await hesapYaz(o, kayit);
    }
  }
  if (sonuc.duzelen.length) await yenidenDene(o, "", sonuc.duzelen);
  return sonuc;
}
/** "Yeniden bağla" yazan ekran açılmadan önce kopuk görünen bağlantı bir kez daha denenir: düzelmişse Mert'ten bir şey istenmez. */
async function kopuklariDene(o) {
  const { baglantilar, hesaplar } = await hesapOku(o);
  if ([...baglantilar, ...hesaplar].some(kopukMu)) await yenile(o, kopukMu);
}

/** Google izni verilen ek kanalı kaydeder (anahtar.js izinGeldi). Aynı kanal yeniden bağlanırsa izni yenilenir, ayarları durur. */
export async function ekKanal(o, { jeton, kanal, biter }) {
  const geri = [[dugme("🔁 Başka Kanal Dene", "/sosyal bagla youtube"), dugme("⬅ Sosyal Medya", "/sosyal")]];
  const token = await o.a.ytAccessToken(o.env).catch(() => null);
  if (token && (await kanalOku(o, token).catch(() => null))?.id === kanal.id) {
    return ciz(o, ["⚠️ <b>BU ZATEN ANA KANALIN</b>", `Bot ${e(kisa(kanal.ad, 60))} kanalına kendiliğinden yüklüyor. Google'ın hesap seçme sayfasında öteki kanalı seç.`], geri);
  }
  const kayit = await hesapOku(o, true);
  let h = kayit.hesaplar.find((x) => x.gizli && x.kanal === kanal.id);
  if (!h) kayit.hesaplar.push((h = { id: hesapNo(kayit, kanal.id), platform: "youtube", kanal: kanal.id, acik: true, plan: null }));
  Object.assign(h, { ad: kisa(kanal.ad, 40), gizli: await sifrele(o.env, jeton), kopuk: false, biter });
  await hesapYaz(o, kayit);
  await yenidenDene(o, "", [h]);
  if (biter) return hesapEkrani(o, h.id, "✅ Bağlandı, tek bir adım kaldı."); // Kalıcı Yap düğmesi o ekranda
  await anaEkran(o, `✅ Bağlandı: ${e(hesapAdi(h))}\n${kaliciNotu()}${await eskiNotu(o)}`);
}

/** Mert'in seçtiği Telegram kanalı ya da grubu. Aynı kanal yeniden seçilirse ayarları durur, düşen yüklemeleri sürer. */
async function telegramKanali(o, kanal, dugmeyle = false) {
  await kanalSecildi(o, dugmeyle);
  let bilgi = await kanalBilgisi(o, kanal);
  if (dugmeyle && bilgi?.neden) {
    await new Promise((bitti) => setTimeout(bitti, 2500)); // Telegram botu yönetici yapmayı kanalı bildirdikten sonra bitirebilir
    bilgi = await kanalBilgisi(o, kanal);
  }
  if (!bilgi || bilgi.neden) {
    return ciz(o, [
      "⚠️ <b>KANAL BAĞLANMADI</b>",
      `Neden: ${bilgi ? bilgi.neden : "Telegram yanıt vermedi"}.`,
      bilgi ? "\nKanalını aç, adına dokun: Yöneticiler → Yönetici Ekle → bu botu seç, <b>mesaj paylaşma</b> izni açık kalsın. Sonra Yeniden Dene'ye bas." : null,
    ], [[dugme("🔄 Yeniden Dene", `/sosyal kanal ${kanal}`, "primary")], [dugme("⬅ Sosyal Medya", "/sosyal"), ANA]]);
  }
  const kayit = await hesapOku(o, true);
  let h = kayit.hesaplar.find((x) => x.platform === "telegram" && x.kanal === bilgi.kanal);
  if (!h) kayit.hesaplar.push((h = { id: hesapNo(kayit, bilgi.kanal), platform: "telegram", acik: true, plan: null }));
  Object.assign(h, bilgi, { kopuk: false, gonderemedi: undefined });
  await hesapYaz(o, kayit);
  await yenidenDene(o, "", [h]);
  await hesapEkrani(o, h.id, "✅ Bağlandı. Bundan sonra yapman gereken bir şey yok.");
}
/** Bağlama beklerken kanaldan iletilen mesaj o kanalı bağlar. Başka mesaj için false döner. */
export async function kanalIletisi(o, msg) {
  const kanal = await iletilenKanal(o, msg);
  if (kanal) await telegramKanali(o, kanal);
  return Boolean(kanal);
}

const bulundu = async (o, yeni) => (yeni.length ? `✅ Bağlandı: ${yeni.map((h) => e(hesapAdi(h))).join(", ")}${await eskiNotu(o)}` : "Buffer'da yeni hesap yok. Hesaplar sayfasında bağladığını kontrol edip yeniden dene.");

/** Anahtar ya da paylaşım yazısı istemine verilen yanıt. Başka mesaj için false döner. */
export async function sosyalYaniti(o, istem, metin, mesajNo) {
  const anahtar = metin.trim();
  if (await kanalVazgec(o, anahtar)) return true;
  // Mert anahtarı almak için tarayıcıya gidip dönünce Telegram'ın yanıt kutusu kapanmış olabilir: istemden sonra gelen tek parça uzun yazı da anahtardır.
  const yanitMi = String(istem || "").startsWith(ISTEM) && !anahtar.startsWith("/");
  const benziyor = /^[\w.~+/=-]{20,}$/.test(anahtar) && /\d/.test(anahtar) && !anahtar.startsWith("/");
  // Anahtar önce denenir: paylaşım yazısı istemine yapıştırılan anahtar videonun başlığı olup yayınlanmasın.
  if (!yanitMi && !(benziyor && (anahtar.startsWith("buf_") || (await o.env.CHAT_MEMORY.get("sosyal_istem"))))) return yaziYaniti(o, istem, metin);
  const silindi = (await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "deleteMessage", { chat_id: o.chatId, message_id: mesajNo }))?.ok;
  const uyari = silindi ? "" : "\n🧹 Mesajını silemedim, içinde anahtar olduğu için sen sil.";
  try {
    if (!/^[\x21-\x7e]{16,}$/.test(anahtar)) throw new Error("bu bir Buffer anahtarına benzemiyor, başında ve sonunda boşluk olmadan tamamını kopyala");
    const { sahip, kanallar } = await bufferHesaplari(anahtar);
    const { hepsi } = await hesaplariYaz(o, { sahip, gizli: await sifrele(o.env, anahtar) }, kanallar);
    await o.env.CHAT_MEMORY.delete("sosyal_istem");
    await yenidenDene(o, "", hepsi);
    await anaEkran(o, `${hepsi.length ? await bulundu(o, hepsi) : "✅ Anahtar çalışıyor ama Buffer'da bağlı hesap yok. Hesap Bağla'dan devam et."}${uyari}`);
  } catch (h) {
    await ciz(o, [`⚠️ <b>BUFFER BAĞLANMADI</b>`, `Neden: ${e(kisa(hataYazisi(h), 200))}${uyari}`], [[git("🔧 Anahtar Sayfası", ANAHTAR_SAYFASI), dugme("🔑 Yeniden Yapıştır", "+/sosyal anahtar", "primary")], [dugme("⬅ Sosyal Medya", "/sosyal")]]);
  }
  return true;
}

// ───────── Komut ve zamanlayıcı ─────────
async function hesapDegistir(o, id, degistir) {
  const kayit = await hesapOku(o, true);
  const h = kayit.hesaplar.find((x) => x.id === id);
  if (h) await hesapYaz(o, (degistir(h), kayit));
  await hesapEkrani(o, id);
}
const cevir = (liste, x) => (liste.includes(x) ? (liste.length > 1 ? liste.filter((y) => y !== x) : liste) : [...liste, x].sort((a, b) => a - b)); // son gün ya da saat kaldırılamaz

/** /sosyal komutunu çalıştırıp true döner. */
export async function sosyalKomutu(cmd, parts, o) {
  if (cmd !== "/sosyal" && cmd !== "/hesaplar") return false;
  const [, is = "", id = "", deger = ""] = parts;
  if (is === "bagla") await baglaEkrani(o, id);
  else if (is === "anahtar") await anahtarIste(o);
  else if (is === "kanal" && /^-\d{1,16}$/.test(id)) await telegramKanali(o, id, deger === "sec");
  else if (is === "yenile") {
    const { yeni, hata } = await yenile(o);
    await anaEkran(o, hata ? `⚠️ ${e(kisa(hataYazisi(hata), 200))}` : await bulundu(o, yeni));
  } else if (is === "hesap") {
    await kopuklariDene(o);
    await hesapEkrani(o, id);
  }
  else if (is === "ac") await hesapDegistir(o, id, (h) => void (h.acik = deger === "1"));
  else if (is === "dil") await hesapDegistir(o, id, (h) => void (h.dil = SURUMLER[deger] ? deger : undefined));
  else if (is === "doldur") {
    await hesapEkrani(o, id, await dolguAyarla(o, id, deger === "1"));
    await sosyalIlerlet(o);
  } else if (is === "plan") {
    // Takvimde videolar zaten takvimin saatlerinde çıkar. Öteki modlarda bütün saatler açık gelir: tek saatle başlayan hesabın sırası her gün uzardı.
    const saatler = (await o.a.yayinModu(o.env)) === "takvim" ? await takvimSaatleri(o) : HESAP_SAATLERI;
    await hesapDegistir(o, id, (h) => void (h.plan = deger === "1" ? h.plan || { gunler: GUNLER.map(([g]) => g).sort(), saatler } : null));
  } else if (is === "gun" && /^[0-6]$/.test(deger)) await hesapDegistir(o, id, (h) => h.plan && (h.plan.gunler = cevir(h.plan.gunler, Number(deger))));
  else if (is === "saat" && HESAP_SAATLERI.includes(Number(deger))) await hesapDegistir(o, id, (h) => h.plan && (h.plan.saatler = cevir(h.plan.saatler, Number(deger))));
  else if (is === "kaldir") {
    const kayit = await hesapOku(o, true);
    const kalkan = kayit.hesaplar.filter((h) => h.b === id || h.id === id);
    if (deger !== "evet" && kalkan.length) {
      await ciz(o, ["🗑 <b>BAĞLANTI KALDIRILSIN MI?</b>", `Bu hesaplara yükleme durur: ${kalkan.map((h) => e(hesapAdi(h))).join(", ")}. Yayındaki videolar silinmez.`], [[dugme("✅ Evet, Kaldır", `/sosyal kaldir ${id} evet`, "danger"), dugme("❌ Vazgeç", "/sosyal")]]);
    } else {
      await hesapYaz(o, { ...kayit, baglantilar: kayit.baglantilar.filter((b) => b.id !== id), hesaplar: kayit.hesaplar.filter((h) => !kalkan.includes(h)) });
      await anaEkran(o, kalkan.some((h) => h.platform === "telegram") ? "✅ Bağlantı kaldırıldı. İstersen botu kanalın yöneticilerinden de çıkarabilirsin." : kayit.baglantilar.some((b) => b.id === id) || kalkan.some((h) => h.gizli) ? "✅ Bağlantı kaldırıldı, anahtarı da silindi." : "✅ Hesap listeden kaldırıldı.");
    }
  } else if (is === "videolar") await videolarEkrani(o);
  else if (is === "sonuc") await sonucEkrani(o);
  else if (is === "video") await kartAc(o, id);
  else if (is === "yazi") await yaziIste(o, id);
  else if (is === "yapay") {
    const meta = await paylasMeta(o.env, id);
    if (meta) await metaYaz(o.env, id, { ...meta, yapay: !yapayMi(meta), gercekci: !yapayMi(meta) });
    await kartAc(o, id);
  }
  else if (is === "paylas" || is === "dene") {
    await (is === "paylas" ? paylas : yenidenDene)(o, id, deger);
    await kartAc(o, id, "🚀 Yola çıktı.");
    await sosyalIlerlet(o);
  } else if (is === "iptal") {
    await vazgec(o, id);
    await kartAc(o, id, "✅ Bu video paylaşılmayacak.");
  } else if (is === "dosya") {
    const meta = await paylasMeta(o.env, id);
    if (!meta || !(await dosyayiYolla(o, id, meta))) await ciz({ ...o, messageId: null }, ["⚠️ Dosya gönderilemedi, kopyası artık botta olmayabilir."], [[dugme("📲 Sosyal Medya", "/sosyal")]]);
  } else {
    await kopuklariDene(o);
    await anaEkran(o);
  }
  return true;
}

/** Yayın günlüğü için kısa durum. Günlük herkese açıktır: hesabın adı, adresi ve kimliği yazılmaz. */
export async function baglantiDurumu(o) {
  const gunler = (ms) => Math.round(ms / 86400000);
  const [{ token, kapali, biter, kalici }, { baglantilar, hesaplar, kimlikler }] = await Promise.all([o.a.ytOturum(o.env), hesapOku(o)]);
  const izin = kalici ? "süresiz izin" : biter ? `izin ${gunler(biter - Date.now())} gün sonra dolar` : "izin süresi bilinmiyor";
  const bagli = o.env.YOUTUBE_BAGLANDI ? `, bottan bağlanalı ${gunler(Date.now() - o.env.YOUTUBE_BAGLANDI)} gün` : "";
  return [
    `YouTube ${token ? "açık" : kapali ? "kapalı" : "yanıt vermedi"} (${izin}${bagli})`,
    ...baglantilar.map((b) => `Buffer anahtarı ${b.bozuk ? "geçersiz" : b.ret ? "bir kez tanınmadı" : "sağlam"}`),
    ...hesaplar.map((h) => `${h.platform} ${h.yok ? "Buffer'da görünmüyor" : h.kopuk ? "kopuk" : engeli(h) && !h.ana ? "yükleme almıyor" : h.acik ? "sağlam" : "kapalı"}${h.biter ? ` (izin ${gunler(h.biter - Date.now())} gün sonra dolar)` : ""}`),
    hesaplar.length ? "" : `başka hesap yok, şimdiye dek bağlanan: ${Object.keys(kimlikler).length}`, // sıfırdan büyükse kaldırılmış ya da kaybolmuştur
  ].filter(Boolean).join("; ");
}

const YAKIN_MS = 2 * 86400000;
/**
 * Her 15 dakikada: vakti gelen videolar yüklenir. Günde bir kez bütün bağlantılar, sorunlu görünenler saatte bir yoklanır: kopan hesap
 * video beklemeden haber verilir, düzelen kendiliğinden sürer. Gece yeni kopma aranmaz, yalnız kopuklar düzeldi mi diye bakılır.
 */
export async function sosyalZamanlayici(o) {
  if (await sosyalIlerlet(o)) return; // yoklama, yükleme olmayan ilk tura kalır: dış istek hakkı ortaktır
  const { baglantilar, hesaplar } = await hesapOku(o);
  if (!hesaplar.length) return; // Mert'in kendi videosu, bağlı hesap olmadan da ana kanala gider: iş yukarıda yürür
  await dolguIlerlet(o, hesaplar);
  const gece = ist().getUTCHours() < YOKLAMA_SAATI;
  const gunluk = !gece && (await o.env.CHAT_MEMORY.get("sosyal_yoklama")) !== gun(Date.now());
  const sorunlu = gece ? kopukMu : suphelimi;
  if (!gunluk && (ist().getUTCMinutes() >= 15 || ![...baglantilar, ...hesaplar].some(sorunlu))) return;
  if (gunluk) {
    await o.env.CHAT_MEMORY.put("sosyal_yoklama", gun(Date.now()));
    await gunlukSonuc(o);
  }
  const { bozulan, duzelen, anahtar } = await yenile(o, gunluk ? undefined : sorunlu);
  const yeniMesaj = { ...o, messageId: null }, adlari = (liste) => liste.map((h) => e(hesapAdi(h))).join(", ");
  if (anahtar) await anaEkran(yeniMesaj, "🔔 Buffer bağlantısı koptu.");
  else if (bozulan.length) await anaEkran(yeniMesaj, `🔔 Yükleme alamayan hesap var: ${adlari(bozulan)}`);
  else if (duzelen.length) await anaEkran(yeniMesaj, `✅ Bağlantısı kendiliğinden düzeldi, yapman gereken bir şey yok: ${adlari(duzelen)}`);
  if (!gunluk) return;
  for (const h of hesaplar.filter((x) => x.gizli && !x.kopuk && x.biter > Date.now() && x.biter < Date.now() + YAKIN_MS)) await hesapEkrani(yeniMesaj, h.id, "⏳ <b>BU KANALIN İZNİ KAPANMAK ÜZERE</b>");
}
