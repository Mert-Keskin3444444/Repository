/**
 * Otopilot (/otopilot): seçilen saatlerde ya da aralıksız, günlük kota dolana kadar kendiliğinden video üretir; iş bitince pod kapanır.
 *
 * Kapalı gelir. Bot kendiliğinden yalnız burada pod açar, bunun izni Mert'in "Aç" düğmesidir; tek istisna ekibin deneme videolarıdır
 * (denemeAyari). Günlük para kotası her zaman vardır; video
 * sayısı kotası 0 ise kaç video üretileceğini para belirler: günlük kota, 30 günlük sınır ve bakiyeden hangisi en az yer bırakıyorsa o.
 * Üretimin kendisi /otofabrika ve kuyrukla aynı yoldan geçer: önce kuyruktaki işler biter, eksik kalanın konusunu bot seçer.
 * Kayıtlar: otopilot (VARSAYILAN'ın alanları + acildi, itibaren), otopilot_gun { gun, verilen, seans, hak, pay, deneme, son, acilis, acilamadi, bitti },
 * otopilot_deneme { bas, kapali, gun, acilis, tekrar }: denemelerin başladığı ve kapatıldığı an, o gün açılan pod, yeniden denenen iş.
 * deneme_disi [id]: deneme başlarken kuyrukta bekleyen, deneme podunun görmeyeceği işler (podunIsleri).
 * pod_harcama { bas, son, acik, saat: $/saat, gunler: { "2027-01-04": $ } }: açık podun gerçek süresi (podSaati).
 */
import { ANA, baglanti, ciz, dugme, e, gecmisOku, gun, hesap, ist, MOD_ADI, olculen, ortalama, para, parcala } from "./panel.js";
import { KART_ADI, KART_SAAT, KARTLAR } from "./runpod.js";
import { fikirSatiri } from "./fikir.js";
import { DENEME_KONUSU, DENEME_TAKIMI, takimAdi, takimSecEkrani, uretimTakimi } from "./takim.js";
import { gunluSaat } from "./takvim.js";

const SAAT = 3600000;
const GUN = 24 * SAAT;
const TUR_MS = SAAT / 4; // zamanlayıcının aralığı
const PENCERE = 6 * SAAT; // seçilen saatten sonra bu kadar içinde başlayamadıysa o saatin üretimi yapılmaz
const ARA_MS = 25 * 60000; // boş GPU yoksa yeniden deneme arası; zamanlayıcı 15 dakikada bir çalışır
const BOS_ARA_MS = 10 * 60000; // deneme boş kartı her turda arar: A40 az bulunuyor (2 Ocak 2027: bir saat arayla bir "az", bir "yok")
const EN_COK_DENEME = 4;
const YEDEK_IS = 2; // aralıksız üretimde pod açıkken sırada bekleyen video: pod arada kapanıp açılmaz, "Durdur" da en çok bunu iptal eder
const MOLA_BITIS = 8; // gece molası 00:00-08:00
const EN_COK_SAAT = 6;
const ACILIS_MS = 3 * 60000; // podun açılması ve kapanması: H100'deki ilk videonun podu 28 dakika açık kaldı, 26,4'ü üretimdi
const OYNAMA = 0.3; // üçten az video varken tutarın ne kadar oynadığı bilinmez, bu pay sayılır

const VARSAYILAN = {
  acik: false, mod: "saat", saatler: ["09:00"], gunler: "", // gunler: "" her gün, yoksa "12345" (pazartesi 1, pazar 7)
  kota: 0, gunluk: 1, sinir: 10, taban: 0, // kota: günlük video sayısı; sinir, taban: 0 kapalı
  bitis: 0, mola: false, haber: true, hatada: true, // hatada: art arda üç hatada kendini kapatır
  takim: "", // ayar takımının kimliği (takim.js); boşsa o günkü video ayarları
};
const SECENEK = { gunluk: [1, 2, 3, 5, 10], sinir: [0, 10, 20, 50, 100], taban: [0, 5, 10, 20], sure: [0, 1, 3, 7, 30] };
const ARALIK = { kota: [0, 50], gunluk: [0.5, 100], sinir: [0, 1000], taban: [0, 1000], sure: [0, 365] };
const SURE_ADI = { 0: "Süresiz", 1: "Bugün", 3: "3 gün", 7: "1 hafta", 30: "1 ay" };
const SAATLER = ["06:00", "09:00", "12:00", "15:00", "18:00", "21:00"];
const GUN_ADI = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"];

const oku = (o, k, v = null) => o.a.kvGet(o.env, k, v, "json");
const yaz = (o, k, v) => o.env.CHAT_MEMORY.put(k, JSON.stringify(v));

/**
 * Ekibin deneme videoları. Mert, 30 Aralık: "Günde vds 3 kere kullanabilirsiniz ona göre kural budur testler ona göre zamanlı yapın youtube
 * yükleyin"; 2 Ocak: "günde video yayınlamayı 6 ya çıkar". Saatler wrangler.toml'daki DENEME_SAATLERI'ndedir, satır silinirse deneme olmaz:
 * "09:00" her gün, "2026-12-30 21:10" bir kereliktir.
 * Her saatte bir video. Boş kart bulunamayan saatin videosu kaybolmaz (Mert, 2 Ocak: "olur"): aynı gün sıradaki saatin podunda çizilir, sıradaki
 * saat sarkmasın diye bir podda en çok POD_VIDEO tane, günün son saatinde kalanların hepsi. Pod günde en çok DENEME_HAK kez açılır, açılıp düşen de sayılır. Mert'in kendi otopilotu açıksa onun ayarı geçerlidir,
 * kendi başlattığı videolar hiç sayılmaz. "Durdur"a basarsa denemeler kalıcı kapanır.
 * Para sınırı (DENEME_GUNLUK) yalnız takılıp uzayan pod içindir: altı deneme A40'ta 2-4 dolar eder (2 Ocak tahmini: video başına 30-45 dakika,
 * 0,30-0,60 dolar; H100'de 6-10 dolardı, sınır 20 idi). Sınır buna yakın olursa günün sonuncusu hiç açılmaz: podun süresi 15 dakikalık
 * turlarla sayılır, gece yarısını geçen video da ertesi güne yazılır. Kartın değiştiği gün H100'le harcanan 6-7 dolar da buna sığar.
 */
const DENEME_HAK = 6, DENEME_GUNLUK = 10, POD_VIDEO = 2;
const DISI = "deneme_disi";
const DENEME_TARZLARI = Object.keys(DENEME_KONUSU); // saatlere sırayla dağılır, bitince baştan
/** Podun takımı: adet kadar film, sonuncusu saatin kendi tarzında, öncekiler ondan önceki saatlerin; arka arkaya iki film aynı tarzda olmasın (takimliAyar). */
const denemeTakimi = (saatler, saat, adet) => {
  const i = Math.max(0, saatler.indexOf(saat)) + DENEME_HAK * DENEME_TARZLARI.length; // geriye sayarken eksiye düşmesin
  return DENEME_TAKIMI + Array.from({ length: Math.max(1, adet) }, (_, k) => DENEME_TARZLARI[(i - k) % DENEME_TARZLARI.length]).reverse().join(",");
};
const denemeSaatleri = (env) => {
  const l = String(env.DENEME_SAATLERI || "").split(",").map((s) => s.trim()).filter((s) => /^(\d{4}-\d\d-\d\d )?([01]\d|2[0-3]):[0-5]\d$/.test(s));
  return { saatler: l.filter((s) => s.length === 5).slice(0, DENEME_HAK), ek: l.filter((s) => s.startsWith(`${gun()} `)).map((s) => s.slice(11)) };
};
const denemeAyari = (x, bas) => ({ ...VARSAYILAN, ...x, acik: true, deneme: true, kota: DENEME_HAK, gunluk: DENEME_GUNLUK, sinir: 0, itibaren: bas, acildi: bas });

/** Denemenin bugünkü hakkı. Pod açılmadan önce düşülür (1), açılmadığı kesinse geri verilir (-1): yarıda kalan tur ve yanıt vermeyen RunPod
 * da sayılmış olur. */
export async function denemeHakki(env, kvGet, n) {
  if (!String((await kvGet(env, "otofabrika_takim")) || "").startsWith(DENEME_TAKIMI)) return; // Mert'in kendi başlattığı üretim
  const x = (await kvGet(env, "otopilot_deneme", null, "json")) || {}, acilis = bugunAcilan(x) + n;
  await env.CHAT_MEMORY.put("otopilot_deneme", JSON.stringify({ ...x, gun: gun(), acilis: Math.max(0, acilis) }));
}
/**
 * Kuyruğun, podun göreceği kısmı. Mert'in kuyrukta beklettiği işler denemeyi durdurmaz, deneme de onları üretmez: kuyrukta durur, Mert "Üret"
 * deyince ya da deneme bitince (hepsiniVer) verilir. Deneme sürerken eklenen iş gizlenmez, açık podda hemen üretilir.
 */
export async function podunIsleri(env, kuyruk) {
  const disi = (kuyruk.length && (await env.CHAT_MEMORY.get(DISI, { type: "json" }))) || [];
  return kuyruk.filter((k) => !disi.includes(String(k.id)));
}
export const hepsiniVer = async (env) => (await env.CHAT_MEMORY.get(DISI)) && env.CHAT_MEMORY.delete(DISI);
const bugunAcilan = (x) => (x?.gun === gun() ? x.acilis || 0 : 0);
/**
 * Hak, senaryo yazılmadan düşülür; yazamayan yazar geri verir (denemeHakki). Yazar yarıda ölürse (2 Ocak: belleği doldu) geri veren olmaz, pod hiç
 * açılmadan günün hakkı biter, 23:00 hiç denenmezdi. d.acilis: denemeden önce o gün açılmış pod; acilan: denemenin gerçekten açtığı.
 */
async function hakkiDuzelt(o, d, acilan) {
  const x = await oku(o, "otopilot_deneme"), sayilan = bugunAcilan(x), dogru = Math.max(0, d.acilis ?? sayilan - d.deneme) + acilan;
  if (dogru < sayilan) await yaz(o, "otopilot_deneme", { ...x, acilis: dogru });
}
const bosKartYok = (d) => Boolean(d.acilamadi && /boş \S+ yok/.test(d.neden)); // kesin ret: açılmış olabilecek bir pod yok

/** Denemenin yeni saati. hak: bu saatin videosu ve bugün boş kart bulunamadığı için çizilemeyenler (parasızlık, kapalı YouTube taşınmaz); verilen, çizilmeyeni saymaz. */
function denemeSaati(onceki, seans) {
  const cizilmedi = bosKartYok(onceki), pay = onceki.pay || 0;
  return { gun: onceki.gun, verilen: Math.max(0, (onceki.verilen || 0) - (cizilmedi ? pay : 0)), seans: seans.ad, hak: 1 + Math.max(0, (onceki.hak ?? pay) - (cizilmedi ? 0 : Math.max(1, pay))), deneme: 0 };
}

export async function otopilotAyari(o) {
  const kayit = await oku(o, "otopilot"), x = denemeSaatleri(o.env);
  const d = !kayit?.acik && x.saatler.length && (await oku(o, "otopilot_deneme"));
  return d?.bas && !d.kapali ? denemeAyari(x, d.bas) : { ...VARSAYILAN, ...kayit };
}
/** Denemeler ilk kez başlamadan Mert'e haber verir. Kayıt haberden önce yazılır: yarıda kalan tur aynı haberi bir daha göndermesin. */
async function denemeyiBaslat(o) {
  const { saatler } = denemeSaatleri(o.env);
  if (!saatler.length || (await oku(o, "otopilot"))?.acik || (await oku(o, "otopilot_deneme"))) return;
  await yaz(o, "otopilot_deneme", { bas: Date.now() });
  await haber(
    o,
    [`🧪 Günde ${saatler.length} deneme videosuna başlıyorum: ${saatler.join(", ")}.`, `Podu kendim açıp kapatırım, biten video yayın ayarına göre YouTube'a gider. Videosu yaklaşık ${para((KART_SAAT * KARTLAR[KART_ADI].dk[1]) / 60)} tutar. Kendi başlattığın videolar bu sayıya girmez.`, "İstemezsen Durdur'a bas, bir daha kendiliğinden başlamaz."],
    [[dugme("🛑 Denemeleri Durdur", "/otopilot kapat", "danger")]]
  );
}
/** Otopilotu kapatır. Denemeler de kalıcı kapanır: "kendiliğinden pod açılmaz" sözü tutulsun. */
async function sondur(o, ayar) {
  const { deneme, ek, ...x } = ayar;
  if (denemeSaatleri(o.env).saatler.length) await yaz(o, "otopilot_deneme", { ...(await oku(o, "otopilot_deneme")), kapali: Date.now() });
  if (deneme) return uretimTakimi(o); // denemenin ayarı Mert'in kendi ayarının üstüne yazılmaz
  await yaz(o, "otopilot", { ...x, acik: false });
}

// ───────── Yazıdan ayara ─────────
const sayi = (x) => Number(String(x).replace(",", "."));
const saatYaz = (s, d = 0) => `${String(s).padStart(2, "0")}:${String(d).padStart(2, "0")}`;
const GUNLER = [/pazartesi/, /sal[ıi]/, /çarşamba|carsamba/, /perşembe|persembe/, /cuma(?!rtesi)/, /cumartesi/, /pazar(?!tesi)/];
const TEK_GUN = "(?:pazartesi|sal[ıi]|çarşamba|carsamba|perşembe|persembe|cumartesi|cuma|pazar)";
const GUN_ARASI = new RegExp(`(${TEK_GUN})(?:(?:den|dan)?\\s*(?:-|–|ile)?\\s*(${TEK_GUN})(?:ya|ye)?\\s*(?:kadar|aras[ıi]\\p{L}*)|\\s*[-–]\\s*(${TEK_GUN}))`, "gu");
// "pazar hariç günde 1 video", "hafta sonları dışında her gün", "pazar günleri üretme": gün sayılıp yalnız o günde üretiliyordu, istenenin tersi
const GUN_HARIC = new RegExp(`(?<!\\p{L})((?:(?:${TEK_GUN}|hafta ?(?:içi|sonu|sonlar))\\p{L}*(?!\\p{L})(?:[\\s,]|(?<!\\p{L})(?:ve|ile|gün\\p{L}*)(?!\\p{L}))*)+)(?:hariç|haric|dışında|disinda|(?:video\\s+)?(?:üretme|çalışma|yapma|çekme|yükleme|olma)(?:s[ıi]n)?(?!\\p{L}|\\s+(?:yap|et)(?!ma|me))|kapalı(?!\\p{L}))`, "gu");
const haftaNolari = (s) => [...(/hafta ?içi/.test(s) ? "12345" : ""), ...(/hafta ?son(?:u|lar)/.test(s) ? "67" : "")], adNolari = (s) => GUNLER.flatMap((g, i) => (g.test(s) ? [String(i + 1)] : []));
/** Yazıdaki günler: "" her gün, "12345" hafta içi; gün geçmiyorsa ya da geriye gün kalmıyorsa undefined. */
function gunleriOku(metin) {
  const haric = [], yazan = [], no = (g) => GUNLER.findIndex((x) => x.test(g)), adlar = ["pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar"];
  const acik = metin.replace(GUN_ARASI, (_, a, b, c) => Array.from({ length: ((no(b || c) - no(a) + 7) % 7) + 1 }, (_, i) => adlar[(no(a) + i) % 7]).join(", ") + " ");
  const kalan = acik.replace(GUN_HARIC, (_, g) => {
    const [hafta, ad] = [haftaNolari(g), adNolari(g)], icinden = ad.length && ad.every((x) => hafta.includes(x)); // "hafta içi, cuma hariç": dışta kalan yalnız cuma
    haric.push(...ad, ...(icinden ? [] : hafta));
    if (icinden) yazan.push(...hafta);
    return " | ";
  });
  yazan.push(...haftaNolari(kalan), ...adNolari(kalan));
  if (!yazan.length && !haric.length) return /her ?gün/.test(metin) ? "" : undefined;
  const gunler = [..."1234567"].filter((g) => (!yazan.length || yazan.includes(g)) && !haric.includes(g)).join("");
  return gunler.length === 7 ? "" : gunler || undefined;
}

/** "günde 5 video, en çok 3 dolar, saat 14:30 ve 21'de, hafta içi" → değişecek ayarlar; anlaşılan bir şey yoksa boş nesne. */
export function metindenAyar(metin) {
  let m = ` ${String(metin || "").toLocaleLowerCase("tr").replace(/\s+/g, " ")} `;
  const x = {};
  // Alınan parça metinden düşer: "3 dolar"ın üçü saat ya da video sanılmasın.
  const al = (desen, is) => { m = m.replace(desen, (...p) => { is(...p); return " | "; }); };
  al(/(?:30 günde|30 günlük|ayda|aylık)[^\d|$]{0,20}\$?\s*(\d+(?:[.,]\d+)?)\s*(?:\$|dolar|usd)?/, (_, n) => (x.sinir = sayi(n)));
  al(/(?:hesapta|bakiyede|kasada)[^\d|]{0,15}\$?\s*(\d+(?:[.,]\d+)?)\s*(?:\$|dolar|usd)?/, (_, n) => (x.taban = sayi(n)));
  al(/(\d+(?:[.,]\d+)?)\s*(?:\$|dolar|usd)|\$\s*(\d+(?:[.,]\d+)?)/, (_, a, b) => (x.gunluk = sayi(a ?? b)));
  al(/(\d+)\s*(?:video|tane|adet|kısa film|short)/, (_, n) => (x.kota = Number(n)));
  al(/paraya göre|paranın yettiği|sınırsız video/, () => (x.kota = 0));
  al(/süresiz/, () => (x.sure = 0));
  al(/(\d+)\s*(gün|hafta|ay)\s*(?:boyunca|sürsün|süreyle|sonra (?:dur|kapan))/, (_, n, b) => (x.sure = Number(n) * { gün: 1, hafta: 7, ay: 30 }[b]));
  const gunler = gunleriOku(m);
  if (gunler !== undefined) x.gunler = gunler;
  if (/aralıksız|araliksiz|durmadan|hiç durma|sürekli|7 ?[/.] ?24|24 ?saat/.test(m)) x.mod = "araliksiz";
  const saatler = [];
  al(/(?<!\d)([01]?\d|2[0-3])[:.]([0-5]\d)(?!\d)/g, (_, s, d) => saatler.push(saatYaz(Number(s), Number(d))));
  al(/(?<!\d)([01]?\d|2[0-3])\s*['’]?(?:da|de|ta|te)(?![\p{L}])/gu, (_, s) => saatler.push(saatYaz(Number(s))));
  al(/saat(?:ler[ıi]?)?\s*:?\s*((?:(?:,|ve|ile|\s)*(?:[01]?\d|2[0-3])(?!\d))+)/, (_, s) => saatler.push(...s.match(/\d+/g).map((n) => saatYaz(Number(n)))));
  if (saatler.length && x.mod !== "araliksiz") Object.assign(x, { mod: "saat", saatler: [...new Set(saatler)].sort().slice(0, EN_COK_SAAT) });
  for (const [k, [az, cok]] of Object.entries(ARALIK)) if (k in x && !(x[k] >= az && x[k] <= cok)) delete x[k];
  return x;
}

// Düğmenin taşıdığı komut en çok 64 bayt: "/otopilot ac a k5 p3 s09:00,21:00 d12345 b7"
const KISA = { kota: "k", gunluk: "p", sinir: "a", taban: "t", gunler: "d", sure: "b" };
export const komutKodu = (x) =>
  [x.mod === "araliksiz" && "m", x.saatler?.length && `s${x.saatler.slice(0, 3).map((s) => s.replace(/^0|:00$/g, "")).join(",")}`, ...Object.entries(KISA).map(([k, h]) => k in x && `${h}${x[k]}`)].filter(Boolean).join(" ");
function koddanAyar(parcalar) {
  const x = {};
  for (const p of parcalar) {
    const [h, d] = [p[0], p.slice(1)];
    const alan = Object.keys(KISA).find((k) => KISA[k] === h);
    if (p === "m") x.mod = "araliksiz";
    else if (h === "s" && /^\d{1,2}(:\d\d)?(,\d{1,2}(:\d\d)?)*$/.test(d)) Object.assign(x, { mod: "saat", saatler: d.split(",").map((s) => saatYaz(...s.split(":"))).filter((s) => s < "24:00") });
    else if (alan === "gunler" && /^[1-7]*$/.test(d)) x.gunler = d;
    else if (ARALIK[alan] && d && Number(d) >= ARALIK[alan][0] && Number(d) <= ARALIK[alan][1]) x[alan] = Number(d);
  }
  return x;
}

/** sure (gün) saklanmaz, bitiş anına çevrilir: 1 bugünün, 3 öbür günün gece yarısıdır. */
function uygula(ayar, { sure, ...x }) {
  return { ...ayar, ...x, ...(x.saatler && !x.saatler.length ? { saatler: ayar.saatler } : {}), ...(sure === undefined ? {} : { bitis: sure ? Date.parse(`${gun(Date.now() + sure * GUN)}T00:00:00+03:00`) : 0 }) };
}

// ───────── Ne zaman, kaç video ─────────
const gunNo = (ts) => ist(ts).getUTCDay() || 7;
const gunUygun = (ayar, ts) => !ayar.gunler || ayar.gunler.includes(gunNo(ts));
const an = (saat, ts) => Date.parse(`${gun(ts)}T${saat}:00+03:00`);
const molada = (ayar, ts) => ayar.mola && ist(ts).getUTCHours() < MOLA_BITIS;

/** Şu an üretilecek pay: { ad, hedef }. hedef: bu ana kadar bugün verilmiş olması gereken video (kota yoksa sonsuz). Zamanı değilse null. */
function simdikiSeans(ayar, simdi) {
  if (!gunUygun(ayar, simdi) || (ayar.bitis && simdi >= ayar.bitis)) return null;
  if (ayar.mod === "araliksiz") return molada(ayar, simdi) ? null : { ad: "araliksiz", hedef: ayar.kota || Infinity, pay: 1 };
  if (ayar.deneme) {
    // Tek seferlik saat denemelerin başladığı andan önceye düşse de geçerlidir.
    const ad = [...ayar.saatler.filter((s) => an(s, simdi) >= ayar.itibaren), ...ayar.ek].sort().findLast((s) => an(s, simdi) <= simdi);
    return ad && simdi < an(ad, simdi) + PENCERE ? { ad, tek: true, pay: 1, son: ![...ayar.saatler, ...ayar.ek].some((s) => s > ad) } : null;
  }
  const i = ayar.saatler.findLastIndex((s) => an(s, simdi) <= simdi);
  if (i < 0 || simdi >= an(ayar.saatler[i], simdi) + PENCERE || an(ayar.saatler[i], simdi) < (ayar.itibaren || 0)) return null;
  // Kota saatlere bölünür; bir saatte üretilemeyen sonrakine kalır.
  return { ad: ayar.saatler[i], hedef: ayar.kota ? Math.ceil((ayar.kota * (i + 1)) / ayar.saatler.length) : Infinity, pay: ayar.saatler.length - i };
}

function sonrakiAn(ayar, simdi) {
  for (let g = 0; g < 8; g++) {
    const t = simdi + g * GUN;
    if (!gunUygun(ayar, t)) continue;
    const anlar = ayar.mod === "araliksiz" ? [an(ayar.mola ? saatYaz(MOLA_BITIS) : "00:00", t)] : ayar.saatler.map((s) => an(s, t));
    const ts = anlar.find((x) => x > simdi);
    if (ts) return ayar.bitis && ts >= ayar.bitis ? null : ts;
  }
  return null;
}

/** Günün pod saati. 2 Ocak 2027'den önce yalnız para yazılıyordu, kart H100'dü: o günlerin saati paradan çıkar. */
export const gununSaati = (kayit, g) => kayit?.sureler?.[g] ?? (Number(kayit?.gunler?.[g]) || 0) / KARTLAR.H100.saat;
/**
 * Üretim podunun açık kaldığı süreyi gün gün paraya çevirir; zamanlayıcının her turunda çağrılır. Geçmişteki tutar yalnız videonun çizildiği
 * dakikalardır: açılış, işler arası bekleme, kapanma ve yarıda düşen pod onda yoktur, kotalar yüzde 15-30 aşılırdı. Bakiyenin düşüşü ölçü
 * alınmaz, içinde diskin kirası da vardır. ucret: açık podların saatlik tutarı; kapanan podunki son turdan bilinir. Pod turun kendisinde açılır ama iki tur arasında kapanır: son aralığın yarısı sayılır.
 */
export async function podSaati(o, acikPod, ucret = 0, simdi = Date.now()) {
  if (acikPod === null) return;
  const x = (await oku(o, "pod_harcama")) || { bas: simdi, gunler: {} };
  if (!acikPod && !x.acik) return;
  const sure = !x.acik ? TUR_MS : Math.min(simdi - x.son, 2 * SAAT) / (acikPod ? 1 : 2);
  const saat = ucret || x.saat || Math.max(1, acikPod) * KART_SAAT;
  const gunler = Object.fromEntries(Object.entries(x.gunler).filter(([g]) => g > gun(simdi - 32 * GUN)));
  const sureler = Object.fromEntries(Object.keys(gunler).map((g) => [g, gununSaati(x, g)])), g = gun(simdi);
  gunler[g] = (gunler[g] || 0) + (sure * saat) / SAAT;
  sureler[g] = (sureler[g] || 0) + (sure * Math.max(1, acikPod)) / SAAT;
  await yaz(o, "pod_harcama", { ...x, son: simdi, acik: acikPod > 0, saat: acikPod ? saat : undefined, gunler, sureler });
}

/** Bir videonun tutarı ortalamadan ne kadar oynuyor: son on üretimin standart sapması (ortalama ile aynı videolar), bilinmiyorsa null. */
function oynama(gecmis) {
  const l = olculen(gecmis).slice(0, 10).map((k) => Number(k.usd) || 0);
  if (l.length < 3) return null;
  const orta = l.reduce((t, x) => t + x, 0) / l.length;
  return Math.sqrt(l.reduce((t, x) => t + (x - orta) ** 2, 0) / (l.length - 1));
}

/**
 * Para kaç yeni videoya yeter? { sigan, yeter, neden, basina, bugun, son30, gunde }. bekleyen: parası daha geçmişe yazılmamış, üretilecek
 * işler; onlara bile yetmiyorsa yeter eksidir. gunde: boş bir günde sığan.
 * Çizimi başlayan video yarıda kesilmez, sınır bu yüzden baştan korunur: podun açılışı (pod kapalıysa) ve tutarların oynama payı da sayılır,
 * ancak onlarla birlikte sığan video verilir. Bir aylık denemelerde 1 dolarlık kota eskiden 1,44 dolara çıkabiliyordu.
 * Hiç üretim yoksa video başına yarım saatlik kart ücreti sayılır. bakiye bilinmiyorsa yalnız kotalara bakılır. pod: pod_harcama; tutulmaya
 * başladığından beri geçmişle ikisinin büyüğü geçerlidir, video başına tutara podun boş geçen payı da eklenir. Bu payla kotayı aşan ama çizimi
 * kotaya sığan video, gün boşsa bir kez yine üretilir: yoksa bir kez düşen pod payı büyütür, üretilmediği için de pay hiç düzelmezdi.
 */
function butce(o, ayar, gecmis, bakiye, pod, bekleyen = 0, simdi = Date.now(), acikPod = 0) {
  const topla = (l) => l.reduce((t, k) => t + (Number(k.usd) || 0), 0);
  const ay = gecmis.filter((k) => k.ts > simdi - 30 * GUN), sayilan = topla(ay.filter((k) => k.ts >= (pod?.bas ?? Infinity)));
  const podAy = Object.entries(pod?.gunler || {}).reduce((t, [g, usd]) => t + (g > gun(simdi - 30 * GUN) ? usd : 0), 0);
  const cizim = ortalama(gecmis)?.usd, basina = cizim ? cizim * (sayilan ? Math.min(2, Math.max(1, podAy / sayilan)) : 1) : KART_SAAT / 2;
  const sapma = oynama(gecmis) ?? OYNAMA * (cizim || basina), acilis = acikPod ? 0 : (KART_SAAT * ACILIS_MS) / SAAT;
  // n video en çok n * tutar + √n * sapma + acilis eder; yere sığan en büyük n.
  const kac = (yer, tutar) => (yer > acilis ? Math.floor(((Math.sqrt(sapma ** 2 + 4 * tutar * (yer - acilis)) - sapma) / (2 * tutar)) ** 2 + 1e-6) : 0);
  const bosGunde = (yer) => kac(yer, basina) || Math.min(1, kac(yer, cizim || basina));
  const bugun = Math.max(topla(gecmis.filter((k) => gun(k.ts) === gun(simdi))), pod?.gunler[gun(simdi)] || 0);
  const son30 = topla(ay) - sayilan + Math.max(sayilan, podAy);
  const enAz = Math.max(ayar.taban, o.a.OTOFABRIKA_MIN_BAKIYE);
  const yerler = [
    [ayar.gunluk - bugun, `Bugünkü para kotan ${para(ayar.gunluk)}, ${para(bugun)} harcandı.`, ", sığmayan yarına kalır"],
    ...(ayar.sinir ? [[ayar.sinir - son30, `30 günlük sınırın ${para(ayar.sinir)}, ${para(son30)} harcandı.`]] : []),
    ...(bakiye === null || bakiye === undefined ? [] : [[bakiye - enAz, `Bakiye ${para(bakiye)}, hesapta en az ${para(enAz)} kalmalı.`]]),
  ];
  const [yer, neden, sonra = ""] = yerler.sort((x, y) => x[0] - y[0])[0];
  const yeter = (bugun ? kac(yer, basina) : bosGunde(yer)) - bekleyen;
  return { yeter, sigan: Math.max(0, yeter), neden: `${neden} Bir video yaklaşık ${para(basina)} tutar${sonra}.`, basina, bugun, son30, gunde: bosGunde(ayar.gunluk) };
}

// ───────── Ekranlar ─────────
const gunMetni = (g) => (!g || g.length === 7 ? "Her gün" : g === "12345" ? "Hafta içi" : g === "67" ? "Hafta sonu" : [...g].map((x) => GUN_ADI[x - 1]).join(", "));
const zamanMetni = (x) => `${gunMetni(x.gunler)} ${x.mod === "araliksiz" ? `aralıksız${x.mola ? ", gece 00-08 molalı" : ""}` : (x.saatler || []).join(", ")}`;
const kotaMetni = (x) => `${x.kota ? `${x.kota} video, ` : ""}en çok ${para(x.gunluk)}${x.kota ? "" : " (kaç video olacağını para belirler)"}`;
/** Asistanın, düğmeye basılmadan önce göstereceği özet; x: metindenAyar. */
export async function ayarMetni(o, x, gecmis) {
  const ayar = uygula(await otopilotAyari(o), x);
  const { gunde } = butce(o, ayar, gecmis, null, await oku(o, "pod_harcama"));
  const adet = Math.min(ayar.kota || Infinity, gunde);
  return `${zamanMetni(ayar)}. Günlük kota: ${kotaMetni(ayar)}, yani günde yaklaşık ${adet} video. Pod kendiliğinden açılır ve ücret yazar`;
}

const sec = (alan, simdiki, ad) => SECENEK[alan].map((x) => dugme(`${x === simdiki ? "✅ " : ""}${ad(x)}`, `/otopilot ${alan} ${x}`));
const anahtar = (acik, ad, komut) => dugme(`${acik ? "🟢" : "⚪"} ${ad}`, `/otopilot ${komut}`);

async function otopilotEkrani(o, ayar, d, not = "") {
  const [gecmis, kuyruk, mod, h, pod, fikir] = await Promise.all([gecmisOku(o), o.a.kuyrukOku(o.env).catch(() => []), o.a.yayinModu(o.env), hesap(o), oku(o, "pod_harcama"), fikirSatiri(o)]);
  const b = butce(o, ayar, gecmis, h?.bakiye ?? null, pod);
  const parayla = b.gunde, gunde = Math.min(ayar.kota || Infinity, parayla);
  const verilen = d?.gun === gun() ? d.verilen || 0 : 0;
  const simdi = Date.now(), sonraki = sonrakiAn(ayar, simdi), seans = simdikiSeans(ayar, simdi);
  const bugunku = d?.gun === gun() && d.seans === seans?.ad ? d : null;
  const siradaki = seans && !bugunku?.bitti ? (bugunku ? "üretim sürüyor" : "şimdi") : sonraki ? gunluSaat(sonraki) : "yok, süresi doluyor";
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      `✈️ <b>OTOPİLOT</b>  •  ${ayar.acik ? "🟢 açık" : "⚪ kapalı"}`,
      "Podu kendisi açar, konuyu ve senaryoyu kendisi seçip üretir, iş bitince podu kapatır.",
      ayar.deneme ? `🧪 Bunlar deneme videoları: pod günde en çok ${ayar.kota} kez açılır. Bir ayarı değiştirirsen otopilot senin ayarınla sürer, Durdur'a basarsan denemeler bir daha kendiliğinden başlamaz.` : null,
      "",
      `🕘 <b>${zamanMetni(ayar)}</b>`,
      `🎯 Günlük kota: <b>${kotaMetni(ayar)}</b>`,
      gunde ? `🧮 Bu para günde yaklaşık <b>${gunde} video</b>, 30 günde ${para(30 * gunde * b.basina)} eder (bir video ${para(b.basina)}).` : `⚠️ Günlük para kotası bir videoya yetmiyor: bir video yaklaşık ${para(b.basina)}.`,
      gunde && ayar.kota > parayla ? `ℹ️ ${para(ayar.gunluk)} günde ${ayar.kota} videoya yetmez, ${parayla} videodan sonra durur.` : null,
      ayar.sinir && 30 * gunde * b.basina > ayar.sinir ? `ℹ️ Bu hızla 30 günlük sınır (${para(ayar.sinir)}) yaklaşık ${Math.max(1, Math.floor(ayar.sinir / (gunde * b.basina)))} günde dolar.` : null,
      `💰 Bugün ${para(b.bugun)}, son 30 günde ${para(b.son30)} harcandı${ayar.sinir ? ` (sınır ${para(ayar.sinir)})` : ""}${h ? ` • bakiye ${para(h.bakiye)}` : ""}`,
      !b.sigan && gunde ? `⚠️ Şu an yeni video üretmez. ${b.neden}` : null,
      ayar.bitis ? `📅 ${gunluSaat(ayar.bitis - 60000).split(" ").slice(0, -1).join(" ")} gününün sonunda kendini kapatır` : null,
      `🚀 Yayın: ${MOD_ADI[mod]}${mod === "manuel" ? ", biten videolar seni bekler" : ""}`,
      kuyruk.length ? `📋 Kuyrukta ${kuyruk.length} iş var, önce onlar üretilir.` : null,
      fikir,
      "",
      ayar.acik ? `⏭ Bugün ${verilen} video verildi • sıradaki: <b>${siradaki}</b>` : "Açmadığın sürece bot kendiliğinden pod açmaz.",
    ],
    [
      [ayar.acik ? dugme("🛑 Otopilotu Durdur", "/otopilot kapat", "danger") : dugme(ayar.mod === "araliksiz" ? "✈️ Aç, Şimdi Başla" : "✈️ Otopilotu Aç", "/otopilot ac", "success")],
      [dugme(`${ayar.mod === "saat" ? "✅ " : ""}🕘 Saatlerinde`, "/otopilot mod saat"), dugme(`${ayar.mod === "araliksiz" ? "✅ " : ""}♾ Aralıksız`, "/otopilot mod araliksiz")],
      ...(ayar.mod === "saat" ? parcala([...new Set([...SAATLER, ...ayar.saatler])].sort().map((s) => dugme(`${ayar.saatler.includes(s) ? "✅ " : ""}${s}`, `/otopilot saat ${s}`)), 3) : []),
      ayar.kota
        ? [dugme("➖", `/otopilot kota ${ayar.kota - 1}`), dugme(`🎬 ${ayar.kota} video`, "/otopilot yaz"), dugme("➕", `/otopilot kota ${ayar.kota + 1}`), dugme("🧮 Paraya göre", "/otopilot kota 0")]
        : [dugme("✅ 🧮 Sayıyı para belirler", "/otopilot kota 0"), dugme("🎬 Ben seçeyim", "/otopilot kota 3")],
      sec("gunluk", ayar.gunluk, (x) => `$${x}`),
      [dugme("✍️ Kotayı Kendim Yazayım", "/otopilot yaz")],
      [dugme("💡 Fikir Defteri", "/fikir"), dugme("⚙️ Diğer Seçenekler", "/otopilot secenek")],
      [dugme("🏭 Şimdi Birkaç Video Üret", "/otofabrika")],
      [ANA],
    ]
  );
}

const secenekEkrani = async (o, ayar, not = "") => {
  const takim = await takimAdi(o, ayar.takim);
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "⚙️ <b>OTOPİLOT SEÇENEKLERİ</b>",
      "",
      `📆 <b>Günler:</b> ${gunMetni(ayar.gunler)}`,
      `📅 <b>Süre:</b> ${ayar.bitis ? `${gunluSaat(ayar.bitis - 60000).split(" ").slice(0, -1).join(" ")} sonuna kadar` : "süresiz"}`,
      `🛡 <b>30 günlük sınır:</b> ${ayar.sinir ? para(ayar.sinir) : "kapalı, yalnız günlük kota geçerli"}`,
      `🏦 <b>Hesapta kalsın:</b> en az ${para(Math.max(ayar.taban, o.a.OTOFABRIKA_MIN_BAKIYE))}`,
      `🎚 <b>Ayar takımı:</b> ${takim ? e(takim) : "yok, o günkü video ayarlarınla üretir"}`,
      "",
      "🌙 Gece molası: aralıksız üretim 00:00-08:00 arası durur.",
      "🧯 Hatada dur: art arda üç üretim başarısız olursa kendini kapatır.",
      "🔔 Başlangıç haberi: kapalıyken yalnız sorun olunca yazar.",
    ],
    [
      ...parcala(GUN_ADI.map((ad, i) => dugme(`${!ayar.gunler || ayar.gunler.includes(i + 1) ? "✅ " : ""}${ad}`, `/otopilot gun ${i + 1}`)), 4),
      sec("sure", ayar.bitis ? null : 0, (x) => SURE_ADI[x]),
      sec("sinir", ayar.sinir, (x) => (x ? `🛡 $${x}` : "🛡 Kapalı")),
      sec("taban", ayar.taban, (x) => (x ? `🏦 $${x}` : "🏦 Kapalı")),
      [anahtar(ayar.mola, "Gece molası", "mola"), anahtar(ayar.hatada, "Hatada dur", "hatada"), anahtar(ayar.haber, "Başlangıç haberi", "haber")],
      [dugme("🎛 Video Ayarları", "/video_ayar"), dugme("🗓 Yayın Takvimi", "/takvim"), dugme("📊 Karne", "/karne")],
      [dugme(`🎚 Takım${takim ? `: ${takim}` : ""}`, "/otopilot takim"), dugme("⬅ Otopilot", "/otopilot")],
      [ANA],
    ]
  );
};

const ISTEM = "✈️ Otopilot ayarı\n";
const ORNEK = "günde 5 video, en çok 3 dolar, saat 14:30 ve 21:00";
const istemAc = (o) =>
  o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    text: `${ISTEM}Ne istediğini bu mesaja yanıt olarak düz yazıyla yaz. Örnekler:\n• ${ORNEK}\n• aralıksız, günde 4 dolar\n• hafta içi saat 9, 2 video, 1 hafta boyunca\n• ayda 40 dolar, hesapta 5 dolar kalsın`,
    reply_markup: { force_reply: true, input_field_placeholder: ORNEK },
  });

/** "Kendim Yazayım" istemine verilen yanıtı uygular; açık değilse açmaz. Mesaj böyle bir yanıt değilse false döner. */
export async function otopilotYaniti(o, istem, metin) {
  if (!String(istem || "").startsWith(ISTEM) || metin.startsWith("/")) return false;
  const x = metindenAyar(metin);
  if (!Object.keys(x).length) await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: `Bunu ayara çeviremedim. Aynı mesaja şöyle yanıtla: ${ORNEK}` });
  else await kaydet(o, x, "✅ Yazdığını ayarladım.");
  return true;
}

async function kaydet(o, x, not, ekran = otopilotEkrani) {
  const { deneme, ek, ...eski } = await otopilotAyari(o); // denemenin ayarına dokunan Mert onu kendi otopilotu yapar
  // Saati geçmiş bir seçim hemen pod açtırmasın: yeni saatler bundan sonrası içindir.
  const ayar = { ...uygula(eski, x), ...("saatler" in x || x.mod || x.acik ? { itibaren: Date.now() } : {}) };
  await yaz(o, "otopilot", ayar);
  if (ekran === secenekEkrani) await secenekEkrani(o, ayar, not);
  else await otopilotEkrani(o, ayar, await oku(o, "otopilot_gun"), not);
  return ayar;
}
/** Bekleyen seri üretim de durur; çizilmekte olan video tamamlanır, sonra pod kendini kapatır. */
const bekleyeniSil = (o) => Promise.all([o.env.CHAT_MEMORY.put("otofabrika_mode", "off"), o.env.CHAT_MEMORY.put("otofabrika_kalan", "0")]);

/** Karnenin bulduğu tutan saat, tek saat seçiliyse onun yerine geçer. */
export const otopilotSaati = (ayar) => (ayar.acik && !ayar.deneme && ayar.mod === "saat" && ayar.saatler.length === 1 ? ayar.saatler[0] : null);
// Mert'in kendi kaydına yazılır: denemeler sürerken onların ayarı oraya girmez, kapalı otopilotu açılmaz.
export const otopilotSaatiYaz = async (o, saat) => yaz(o, "otopilot", { ...VARSAYILAN, ...(await oku(o, "otopilot")), saatler: [saat], itibaren: Date.now() });

/** Otopilot komutuysa çalıştırıp true döner. */
export async function otopilotKomutu(cmd, parts, o) {
  if (cmd !== "/otopilot") return false;
  const [, is = "", deger = ""] = parts;
  const ayar = await otopilotAyari(o);
  const sayisi = deger !== "" && ARALIK[is] && Number(deger) >= ARALIK[is][0] && Number(deger) <= ARALIK[is][1];
  if (is === "ac") {
    const yeni = await kaydet(o, { ...koddanAyar(parts.slice(2)), acik: true, acildi: Date.now(), ...(ayar.bitis && ayar.bitis <= Date.now() ? { sure: 0 } : {}) }, "✅ Otopilot açıldı. İstediğin an buradan durdurursun.");
    const d = await oku(o, "otopilot_gun");
    if (d?.gun === gun() && d.bitti) await yaz(o, "otopilot_gun", { gun: d.gun, verilen: d.verilen || 0 }); // yeniden açan Mert, bugün için bekleme istemez
    const h = yeni.mod === "araliksiz" && (await hesap(o));
    if (h) await otopilotZamanlayici({ ...o, messageId: null }, h.bakiye, h.uretim.length);
  } else if (is === "kapat") {
    if (ayar.acik) await Promise.all([bekleyeniSil(o), sondur(o, ayar)]); // kapalıyken Mert'in kendi başlattığı seri üretime dokunulmaz
    await kaydet(o, { acik: false }, "🛑 Otopilot durdu, kendiliğinden pod açılmaz. Çizilmekte olan video varsa tamamlanır, sonra pod kapanır. Beklemek istemezsen Podlar ekranından hemen kapatabilirsin.");
  } else if (is === "mod" && ["saat", "araliksiz"].includes(deger)) await kaydet(o, { mod: deger }, "✅ Kaydedildi.");
  else if (is === "saat" && /^([01]\d|2[0-3]):[0-5]\d$/.test(deger)) {
    const saatler = ayar.saatler.includes(deger) ? ayar.saatler.filter((s) => s !== deger) : [...ayar.saatler, deger].sort();
    if (!saatler.length || saatler.length > EN_COK_SAAT) await otopilotEkrani(o, ayar, await oku(o, "otopilot_gun"), saatler.length ? `⚠️ En çok ${EN_COK_SAAT} saat seçilebilir.` : "⚠️ En az bir saat kalmalı. Durdurmak için üstteki düğmeyi kullan.");
    else await kaydet(o, { saatler }, "✅ Saatler değişti.");
  } else if (is === "gun" && /^[1-7]$/.test(deger)) {
    const eski = ayar.gunler || "1234567";
    const gunler = eski.includes(deger) ? eski.replace(deger, "") : [...eski, deger].sort().join("");
    if (!gunler) await secenekEkrani(o, ayar, "⚠️ En az bir gün kalmalı.");
    else await kaydet(o, { gunler: gunler.length === 7 ? "" : gunler }, "✅ Günler değişti.", secenekEkrani);
  } else if (sayisi) await kaydet(o, { [is]: is === "kota" ? Math.round(Number(deger)) : Number(deger) }, "✅ Kaydedildi.", ["kota", "gunluk"].includes(is) ? otopilotEkrani : secenekEkrani);
  else if (["mola", "hatada", "haber"].includes(is)) await kaydet(o, { [is]: !ayar[is] }, `✅ ${ayar[is] ? "Kapatıldı" : "Açıldı"}.`, secenekEkrani);
  else if (is === "takim" && !deger) await takimSecEkrani(o, ayar.takim);
  else if (is === "takim") {
    const ad = await takimAdi(o, deger);
    if (ad || deger === "yok") await kaydet(o, { takim: ad ? deger : "" }, ad ? `✅ Otopilot artık <b>${e(ad)}</b> takımıyla üretir.` : "✅ Otopilot o günkü video ayarlarınla üretir.", secenekEkrani);
    else await takimSecEkrani(o, ayar.takim);
  } else if (is === "secenek") await secenekEkrani(o, ayar);
  else if (is === "yaz") await istemAc(o);
  else await otopilotEkrani(o, ayar, await oku(o, "otopilot_gun"));
  return true;
}

const haber = (o, satirlar, tuslar = []) => ciz(o, ["✈️ <b>OTOPİLOT</b>", ...satirlar], [...tuslar, [dugme("✈️ Otopilot", "+/otopilot"), dugme("⚡ Panel", "+/panel")]]);

/** Zamanlayıcıdan 15 dakikada bir çağrılır. bakiye ve acikPod RunPod okunamadıysa null gelir: o turda karar verilmez. */
export async function otopilotZamanlayici(o, bakiye, acikPod) {
  const { env, a } = o;
  await denemeyiBaslat(o);
  const ayar = await otopilotAyari(o);
  const simdi = Date.now();
  if (!ayar.deneme && (ayar.acik || acikPod === 0)) await hepsiniVer(env); // denemeler durduruldu ya da yerini Mert'in otopilotu aldı
  if (!ayar.acik || bakiye === null || acikPod === null) return;
  if (ayar.bitis && simdi >= ayar.bitis) {
    await Promise.all([bekleyeniSil(o), sondur(o, { ...ayar, bitis: 0 })]);
    return haber(o, ["📅 Seçtiğin süre doldu, kendimi kapattım. Kendiliğinden pod açılmaz."], [[dugme("✈️ Yeniden Aç", "/otopilot ac", "success")]]);
  }
  const seans = simdikiSeans(ayar, simdi);
  const kayit = await oku(o, "otopilot_gun");
  const bugunku = kayit?.gun === gun(simdi) ? kayit : { gun: gun(simdi), verilen: 0 };
  const kalan = (await a.kvGet(env, "otofabrika_mode")) === "on" ? Number(await a.kvGet(env, "otofabrika_kalan", "0")) || 0 : 0;
  if (ayar.deneme && !acikPod && bugunku.deneme && !bugunku.bitti && !bugunku.acilamadi && simdi - bugunku.son >= ARA_MS && !((await oku(o, "pod_son"))?.ts >= bugunku.son) && !(await a.yazarDurumu(env, "fabrika")).suruyor) await hakkiDuzelt(o, bugunku, 0); // o saatten beri açma isteği hiç gitmedi
  const suruyor = seans && kalan && !(bugunku.bitti && bugunku.seans === seans.ad);
  if (ayar.deneme && !acikPod && !suruyor && String(await a.kvGet(env, "otofabrika_takim")).startsWith(DENEME_TAKIMI)) {
    await Promise.all([bekleyeniSil(o), uretimTakimi(o), hepsiniVer(env)]); // deneme bitti, hakkı doldu ya da saati geçti: işi, 15 saniyesi ve konusu Mert'in üretimine kalmaz
  }
  if (!seans) {
    if (ayar.mod === "araliksiz" && kayit?.seans === "araliksiz" && kalan) await bekleyeniSil(o); // mola ya da seçilmeyen gün: sıradakiler beklesin
    return;
  }
  const d = bugunku.seans === seans.ad ? bugunku : ayar.deneme ? denemeSaati(bugunku, seans) : { gun: bugunku.gun, verilen: bugunku.verilen || 0, seans: seans.ad, deneme: 0 };
  const kaydet = (ek) => yaz(o, "otopilot_gun", { ...d, ...ek });
  if (d.bitti) return;
  const araliksiz = seans.ad === "araliksiz";
  if (acikPod > 0 && !araliksiz) {
    if (ayar.deneme && d.deneme && !d.acilamadi) await hakkiDuzelt(o, d, 1);
    if (d.deneme) await kaydet({ bitti: true }); // pod açıldı; açık pod Mert'in başlattığı üretiminse kapanması beklenir
    return;
  }
  if (acikPod > 0 && kalan >= YEDEK_IS) return;
  let [kuyruk, gecmis, harcama] = await Promise.all([a.kuyrukOku(env), gecmisOku(o), oku(o, "pod_harcama")]);
  if (!acikPod && d.deneme) {
    if (simdi - d.son < (ayar.deneme && bosKartYok(d) ? BOS_ARA_MS : ARA_MS) || (await a.yazarDurumu(env, "fabrika")).suruyor) return;
    // Yazar podu senaryo bitince açar: hazır senaryo hâlâ duruyorsa pod onu hiç almamıştır. Denemenin tek işi podda sıfıra iner: duruyorsa ya pod açılmamış ya da senaryo yazılamamıştır.
    const hazir = await a.kvGet(env, "otofabrika_hazir");
    const alinmadi = kalan > 0 && (hazir || ayar.deneme);
    const acilmadi = d.acilamadi || alinmadi;
    if (!acilmadi && !araliksiz) return kaydet({ bitti: true });
    if (acilmadi && !araliksiz && d.deneme >= EN_COK_DENEME && !(ayar.deneme && (hazir || d.acilamadi))) { // denemenin boş kartı saatinin sonuna kadar aranır
      await kaydet({ bitti: true, verilen: d.verilen - (d.pay || 0) }); // üretilemeyen pay sonraki saate kalır
      return haber(o, [`${ayar.deneme && !d.acilamadi && !hazir ? "✍️ Deneme videosunun senaryosu yazılamadı." : d.neden || "⏳ Pod açılamadı."} Sonraki saatte yeniden denerim.`], [[dugme("▶️ Şimdi Dene", "/uret_baslat")]]);
    }
    if (acilmadi) Object.assign(d, { verilen: d.verilen - (d.pay || 0), pay: 0 }); // bu turda yine açılmazsa ikinci kez düşülmez
    else {
      // Açılıp video çıkarmadan kapanan pod geçmişe hata yazmaz: aralıksız üretim onu gün boyu açıp durmasın.
      d.bos = gecmis[0]?.ts > d.son ? 0 : (d.bos || 0) + 1;
      if (d.bos >= 2) {
        await kaydet({ bitti: true });
        await bekleyeniSil(o);
        return haber(o, ["⏸ Bugünlük durdum. Pod iki kez açıldı ama video çıkmadan kapandı."], [[dugme("🩺 Sistem", "+/sistem"), dugme("🎞 Geçmiş", "+/gecmis")]]);
      }
      d.deneme = 0;
    }
  }

  let denemeDisi = [];
  if (ayar.deneme) {
    const x = await oku(o, "otopilot_deneme");
    if (bugunAcilan(x) >= DENEME_HAK) return kaydet({ bitti: true });
    if (await a.kvGet(env, "pod_bekliyor")) return; // Mert'in başlattığı üretim boş kart bekliyor: kart önce onun
    // Podu düşen denemenin kuyrukta kalan işi sıradaki denemenin kendisi olur, bir kez; yine düştüyse kuyruktan çıkar, Mert'in poduna kalmasın.
    if (kuyruk.some((k) => k.id === x.tekrar) && (await a.kuyruktanSil(env, x.tekrar))) await haber(o, ["🧪 Bir deneme videosu iki kez yarıda kaldı, işini kuyruktan çıkardım."]);
    denemeDisi = kuyruk.filter((k) => !k.deneme || k.id === x.tekrar).map((k) => String(k.id));
    kuyruk = kuyruk.filter((k) => !denemeDisi.includes(String(k.id)));
  }
  const son = gecmis.slice(0, 3);
  if (ayar.hatada && son.length === 3 && son.every((k) => ["hata", "yuklenemedi"].includes(k.durum) && k.ts > (ayar.acildi || 0))) {
    await Promise.all([bekleyeniSil(o), sondur(o, ayar)]);
    return haber(o, ["⏸ <b>Durdum.</b> Son üç üretim hata verdi ya da YouTube'a yüklenemedi, boşa para harcanmasın diye kapandım.", "Nedeni düzelince yeniden açabilirsin."], [[dugme("🎞 Geçmiş", "+/gecmis"), dugme("🩺 Sistem", "+/sistem")]]);
  }
  // Açık podun çizdiği videonun ve sırada bekleyenlerin parası daha geçmişe yazılmadı.
  const { sigan, yeter, neden, basina } = butce(o, ayar, gecmis, bakiye, harcama, kuyruk.length + (acikPod > 0 ? kalan + 1 : 0), simdi, acikPod);
  const kotadan = seans.tek ? Math.min(d.hak || 1, seans.son ? DENEME_HAK : POD_VIDEO) : seans.hedef - d.verilen;
  const istenen = Math.min(kotadan - (araliksiz ? 0 : Math.min(kuyruk.length, kotadan)), araliksiz ? YEDEK_IS - (acikPod > 0 ? kalan : 0) : Math.ceil(sigan / seans.pay));
  const yeni = Math.max(0, Math.min(istenen, sigan));
  if (araliksiz && kotadan <= 0) {
    await kaydet({ bitti: true });
    return ayar.haber && haber(o, [`🎯 Günlük kotan doldu: ${d.verilen} video. Sıradaki üretim ${gunluSaat(sonrakiAn(ayar, simdi) || simdi + GUN)}.`]);
  }
  if (kotadan <= 0) return kaydet({ bitti: true });
  // Açık poddaki işler bitince hesap kesinleşir: tahmin tuttuysa yer açılır.
  if (!yeni && acikPod > 0) return;
  if (yeter < 0 || (!yeni && !kuyruk.length)) {
    await kaydet({ bitti: true });
    return haber(o, [`⏸ Bugünlük durdum. ${neden}`, kuyruk.length ? `📋 Kuyruktaki ${kuyruk.length} iş bekliyor: hepsi birden sığmıyor. Kotayı artırabilir ya da onları kendin başlatabilirsin.` : null], [[dugme("🎯 Kotayı Değiştir", "+/otopilot"), baglanti("💳 Bakiye Yükle", "https://www.runpod.io/console/user/billing")]]);
  }
  const pay = araliksiz ? yeni : yeni + Math.min(kuyruk.length, kotadan);
  if (acikPod > 0) {
    await kaydet({ verilen: d.verilen + yeni, deneme: 0 });
    if (yeni) await uretimTakimi(o, ayar.takim);
    await Promise.all([env.CHAT_MEMORY.put("otofabrika_kalan", String(kalan + yeni)), env.CHAT_MEMORY.put("otofabrika_mode", "on")]);
    return;
  }

  // Yüklenemeyecek videoya para harcanmaz: nöbetçi (nobetci.js) oturumun açıldığını görünce üretim kendiliğinden başlar.
  if ((await a.kvGet(env, "nobetci", null, "json"))?.youtube === "kapali") {
    if (d.engel) return;
    await kaydet({ engel: true });
    return haber(o, ["🔑 YouTube oturumu kapalı, biten video yüklenemez. Bağladığında üretime kendim başlarım."], [[dugme("🔑 YouTube'u Bağla", "+/youtube_bagla", "primary")]]);
  }

  // Önce kayıt: tur yarıda kalırsa 15 dakika sonra ikinci pod açılmasın.
  const deneme = d.deneme + 1, sonra = { deneme, son: simdi, pay, verilen: d.verilen + pay, ...(ayar.deneme && { acilis: bugunAcilan(await oku(o, "otopilot_deneme")) }) };
  await kaydet({ ...sonra, acilamadi: false });
  if (yeni || ayar.deneme) await uretimTakimi(o, ayar.deneme ? denemeTakimi(ayar.saatler, seans.ad, yeni) : ayar.takim);
  await Promise.all([env.CHAT_MEMORY.put("otofabrika_kalan", String(yeni)), env.CHAT_MEMORY.put("otofabrika_mode", yeni ? "on" : "off")]);
  if (ayar.deneme) {
    await yaz(o, DISI, denemeDisi);
    await denemeHakki(env, a.kvGet, 1);
  }
  const { pod } = yeni ? await a.fabrikaBaslat({ ...o, messageId: null }) : { pod: await a.uretimPoduAc(env) };
  if (ayar.deneme && pod && (pod.zaten || !(pod.ok || pod.belirsiz))) await denemeHakki(env, a.kvGet, -1); // pod boşsa yazar açacak: fabrikaYaz
  if (ayar.deneme && kuyruk.length && pod.ok) await yaz(o, "otopilot_deneme", { ...(await oku(o, "otopilot_deneme")), tekrar: kuyruk[0].id });
  if (pod?.ikinci) {
    // Boş GPU beklenmiyor, Mert'in kararı gerekiyor (açık deneme podu, tek videoya yetmeyen para): yarım saatte bir aynı engele çarpılmaz.
    await kaydet({ ...sonra, verilen: d.verilen, bitti: true });
    return haber(o, [String(pod.not).split("\n")[0].replace(/ O kapanınca yeniden dene\..*/, "").replace(/[<>&]/g, " "), "Bugünlük bekliyorum. Sorun kalkınca Otopilotu Başlat'a bas."], [[dugme("✈️ Otopilotu Başlat", "/otopilot ac", "success"), dugme(pod.ikinci, "+/uret_baslat ikinci")]]);
  }
  const acilmadi = Boolean(pod && !pod.ok);
  if (acilmadi) await kaydet({ ...sonra, acilamadi: true, neden: String(pod.not).split("\n")[0].replace(/[<>&]/g, " ").slice(0, 200) });
  if ((deneme > 1 && !(ayar.deneme && d.acilamadi && !acilmadi)) || (!ayar.haber && !acilmadi) || (araliksiz && !acilmadi && d.verilen > 0)) return; // her denemede ve her partide aynı haber gelmesin
  const adet = kuyruk.length + yeni;
  if (ayar.deneme) return haber(o, [acilmadi ? `🧪 Deneme videosu için ${pod.bosYok ? `boş ${KART_ADI} yok, 15 dakikada bir` : "pod henüz açılamadı, yarım saatte bir"} yeniden deneyeceğim.` : `🧪 Günün ${pay > 1 ? `${sonra.verilen - pay + 1}-${sonra.verilen}. deneme videoları` : `${sonra.verilen}. deneme videosu`} başladı (günde en çok ${DENEME_HAK}).${pay > 1 ? ` Boş ${KART_ADI} bulunamayan saatin videosu da bu podda çizilecek.` : ""}`], [[dugme("🛑 Denemeleri Durdur", "/otopilot kapat", "danger")]]);
  await haber(
    o,
    [
      acilmadi ? "Pod henüz açılamadı, yarım saatte bir yeniden deneyeceğim." : araliksiz ? "♾ Aralıksız üretim başladı, günlük kota dolana kadar sürer." : `<b>${adet} video</b> için başladım.`,
      kuyruk.length ? `📋 ${kuyruk.length} iş kuyruktan${yeni ? `, ${yeni} yeni video` : ""}` : null,
      yeni ? await fikirSatiri(o) : null,
      pod ? String(pod.not).replace(/[<>&]/g, " ") : "✍️ İlk senaryo yazılıyor, bitince pod açılır.",
      `🎯 Günlük kota: ${kotaMetni(ayar)} • bir video ~${para(basina)} • bakiye ${para(bakiye)}`,
    ],
    [[dugme("🛑 Otopilotu Durdur", "/otopilot kapat", "danger")]]
  );
}
