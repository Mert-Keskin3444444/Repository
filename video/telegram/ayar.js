/**
 * Yeni videoların ayarları (/video_ayar, sihirbazın ilk ekranı), yayın modu ve Oto-Fabrika ekranı.
 *
 * Her ayarın KV anahtarı, seçenekleri ve varsayılanı yalnız VIDEO_AYAR'da yazar; okuma, yazma ve ekranlar oradan çıkar.
 * Yeni ayar eklemek için tabloya bir satır yeter. Listede olmayan değer ne yazılır ne okunur: bozuk kayıt üretime gitmez.
 */
import { ABONE, ALTYAZILAR, imzaOku } from "./gorunum.js";
import { ANA, ciz, dugme, e, hesap, ortalama, para } from "./panel.js";
import { fikirSatiri } from "./fikir.js";
import { muzigimSecili } from "./muzigim.js";
import { sesimSozu } from "./sesim.js";
import { takimliAyar, uretimTakimi } from "./takim.js";
import { kapiAcik, kapiTusu, kapiYaz } from "./kalite_kapisi.js";
import { bosaltTusu, kalanPlanNotu } from "./takvim.js";
import { GRUPLAR, ornekResmi } from "./tarz.js";

const PARCA_SN = 5;
// Yakın plan başına yaklaşık ek süre ve maliyet; kaç tane çizileceğini Python tarafı sınırlar (yakinPlan onunla aynı olmalı).
const YAKIN_PLAN_DK = 8;
const YAKIN_PLAN_USD = 0.08;

// Anahtarlar otonom_audio.RUHLAR ile aynıdır (test denetler).
const ANLATICI_SES = {
  oto: { ad: "🎭 Oto", ne: "hikâyenin duygusuna göre ben seçerim" },
  korku: { ad: "😱 Gerilim", ne: "kalın, gergin" },
  huzun: { ad: "💧 Hüzün", ne: "dokunaklı, sıcak" },
  eglence: { ad: "😄 Eğlence", ne: "neşeli, genç" },
  belgesel: { ad: "🌍 Belgesel", ne: "bilge, güven veren" },
  huzur: { ad: "🌿 Huzur", ne: "yumuşak, sakin" },
  macera: { ad: "⚔️ Macera", ne: "güçlü, heyecanlı" },
  masal: { ad: "🧚 Masal", ne: "tatlı, sıcak" },
  sinematik: { ad: "🎬 Sinematik", ne: "duygulu" },
};
export const anlaticiMi = (x) => Object.hasOwn(ANLATICI_SES, x);
export const anlaticiAdi = (x) => ANLATICI_SES[anlaticiMi(x) ? x : "oto"].ad;

export const VIDEO_AYAR = {
  yayin: { kv: "wiz_yayin", ad: "📤 Tür", varsayilan: "short", ne: "Videonun yönü ve YouTube'daki yeri.", degerler: { short: { ad: "📱 Short (dikey)" }, video: { ad: "🖥 Video (yatay)" } } },
  sure: { kv: "wiz_sure", ad: "⏱ Süre", varsayilan: "15", ne: "Her 5 saniye ayrı bir sahnedir; süre uzadıkça üretim ve maliyet de uzar.", degerler: Object.fromEntries([5, 10, 15, 20, 25, 30].map((n) => [n, { ad: `${n} sn` }])) },
  res: { kv: "wiz_res", ad: "📺 Kalite", varsayilan: "720p60", ne: "Hepsi 60 fps. Yüksek kalite daha uzun sürer.", degerler: { "720p60": { ad: "720p" }, "1080p60": { ad: "1080p" }, "4K60": { ad: "4K" } } },
  kurgu: {
    kv: "wiz_kurgu", ad: "🎬 Kurgu", varsayilan: "sinema", ne: `Her yakın plan üretime yaklaşık ${YAKIN_PLAN_DK} dakika ve $${YAKIN_PLAN_USD} ekler. 15 saniyeden kısa videoda çekilmez.`,
    degerler: { sinema: { ad: "🎬 Sinema", ne: "sahnelerin ortasına yakın plan kesilir" }, sade: { ad: "⚡ Sade", ne: "sahne başına tek plan, en hızlısı" } },
  },
  konusma: {
    kv: "wiz_konusma", ad: "🎭 Konuşma", varsayilan: "kapali", ne: "Her tür videoda geçerlidir; hayvan, doğa ve nesne videolarını yine anlatıcı okur.",
    degerler: { kapali: { ad: "🎙 Anlatıcı", ne: "hikâyeyi dış ses anlatır" }, acik: { ad: "🎭 Kişiler konuşur", ne: "ekrandaki kişiler kendi sesiyle konuşur, dudakları söze uyar" } },
  },
  anlatici: { kv: "wiz_anlatici", ad: "🎙 Anlatıcı", varsayilan: "oto", ne: "Sesi ve müziğin havasını belirler. Dizilerde ilk bölümün sesi sürer.", degerler: ANLATICI_SES },
  // ust: seçenekleri kendi ekranında değil o ayarın ekranında durur
  cins: { kv: "wiz_cins", ad: "👤 Anlatan", varsayilan: "oto", ust: "anlatici", degerler: { oto: { ad: "👥 Fark etmez" }, kadin: { ad: "👩 Kadın" }, erkek: { ad: "👨 Erkek" } } },
  muzik: { kv: "wiz_muzik", ad: "🎵 Müzik", varsayilan: "oto", ust: "anlatici", degerler: { oto: { ad: "🎵 Müzik normal" }, kisik: { ad: "🔉 Kısık müzik" }, yok: { ad: "🔇 Müziksiz" } } },
  tts: {
    kv: "wiz_tts", ad: "🔊 Ses motoru", varsayilan: "oto", ne: "Seçtiğin motor çalışmazsa sıradakine geçilir.",
    degerler: { oto: { ad: "🎭 Oto", ne: "VoxCPM2, olmazsa Chatterbox" }, trendyol: { ad: "Trendyol", ne: "Türkçeye özel model" }, chatterbox: { ad: "Chatterbox", ne: "yedek motor" } },
  },
  acilis: {
    kv: "wiz_acilis", ad: "⏪ Açılış", varsayilan: "kapat", ne: "Sonu Başta'da video yaklaşık 2 saniye uzar, üretim süresi değişmez. Seçmeli, konuşmalı ve 15 saniyeden kısa videoda olmaz.",
    degerler: { kapat: { ad: "▶️ Düz", ne: "hikâye baştan başlar" }, ac: { ad: "⏪ Sonu Başta", ne: "çözümden hemen önceki an başta görünür, sonra başa dönülür" } },
  },
  altyazi: { kv: "wiz_altyazi", ad: "🔤 Altyazı", varsayilan: "oto", ekran: "/altyazi", degerler: ALTYAZILAR },
};
/** Ekranda görünen ve işe yazılan ayarlar. */
export const acikAyarlar = () => Object.entries(VIDEO_AYAR).filter(([, t]) => !t.gizli);
const alanMi = (x) => acikAyarlar().some(([k]) => k === x);
const degerAdi = (alan, d) => VIDEO_AYAR[alan].degerler[d].ad;

/** Yazılan değeri tablodaki anahtara çevirir ("4k", "20sn", "1080p"); yoksa boş. */
export function degerBul(alan, ham) {
  const x = String(ham || "").toLowerCase();
  if (alan === "tts" && x === "voxcpm2") return "oto"; // Oto zaten VoxCPM2 ile başlar; eski düğmeler ve kayıtlar geçerli kalsın
  const sade = alan === "sure" ? x.replace(/\D/g, "") : x;
  return Object.keys(VIDEO_AYAR[alan].degerler).find((k) => [k.toLowerCase(), k.toLowerCase().replace(/60$/, "")].includes(sade)) || "";
}

/** Yeni video ayarları. Site, asistan, dizi ve oto-fabrika da bunu okur. */
export async function videoAyari(env, kvGet) {
  const alanlar = acikAyarlar();
  const [imza, abone, sesim, muzigim, ...degerler] = await Promise.all([imzaOku(env, kvGet), kvGet(env, ABONE), sesimSozu(env, kvGet), muzigimSecili(env, kvGet), ...alanlar.map(([, t]) => kvGet(env, t.kv))]);
  const a = Object.fromEntries(alanlar.map(([k, t], i) => [k, degerBul(k, degerler[i]) || t.varsayilan]));
  return { ...a, sure: Number(a.sure), sahne: Math.ceil(Number(a.sure) / PARCA_SN), ...(imza === undefined ? {} : { imza }), ...(abone ? { abone: true } : {}), ...(sesim ? { sesim } : {}), ...(muzigim ? { muzigim } : {}) };
}

/** Kaydeder ve yeni ayarları döndürür. KV'den yeniden okunmaz: başka bölgenin eski kopyası ekranda görünmesin. */
export async function ayarYaz(o, ayar, alan, deger) {
  if (String(ayar[alan]) !== deger) await o.env.CHAT_MEMORY.put(VIDEO_AYAR[alan].kv, deger);
  const sure = alan === "sure" ? Number(deger) : ayar.sure;
  return { ...ayar, [alan]: deger, sure, sahne: Math.ceil(sure / PARCA_SN) };
}

const yakinPlan = (ayar) => (ayar.kurgu !== "sinema" ? 0 : ayar.sahne >= 6 ? 2 : ayar.sahne >= 3 ? 1 : 0);
const anlaticiEki = (ayar) => [ayar.sesim ? `🎤 ${e(ayar.sesim.ad)}` : ayar.cins !== "oto" && degerAdi("cins", ayar.cins), ayar.muzigim && ayar.muzik !== "yok" && `🎼 ${e(ayar.muzigim.ad)}`, ayar.muzik !== "oto" && degerAdi("muzik", ayar.muzik)].filter(Boolean).map((x) => ` • ${x}`).join("");
const ozetSatirlari = (ayar) => acikAyarlar().filter(([, t]) => !t.ust).map(([k, t]) => `${t.ad}: <b>${degerAdi(k, ayar[k])}</b>${k === "sure" ? ` (${ayar.sahne} sahne)` : k === "anlatici" ? anlaticiEki(ayar) : ""}`);
export const ayarOzeti = (ayar) => ["yayin", "sure", "res"].map((k) => degerAdi(k, ayar[k])).join(" • ");

/** Aynı ayarla üretilmiş videolar varsa süre ve maliyet; yoksa boş, uydurma tahmin gösterilmez. */
async function tahmin(o, ayar) {
  const ort = ortalama(await o.a.kvGet(o.env, "uretim_gecmis", [], "json"), { cozunurluk: ayar.res, sure: ayar.sure, ara_cekimler: Array(yakinPlan(ayar)) }, true);
  return ort ? `📈 Bu ayarla üretilenlerin ortalaması: ${Math.round(ort.dk)} dk • ${para(ort.usd)}` : null;
}

const sesDugmesi = (ayar) => dugme(`🎤 Ses Klonla${ayar.sesim ? `: ${ayar.sesim.ad}` : ""}`, "/sesim");

async function videoAyarEkrani(o, ayar, not = "") {
  const n = yakinPlan(ayar);
  const farkli = acikAyarlar().some(([k, t]) => String(ayar[k]) !== t.varsayilan);
  const tuslar = acikAyarlar().filter(([, t]) => !t.ust).map(([k, t]) => dugme(t.ad, t.ekran || `/video_ayar ${k}`));
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🎛 <b>VİDEO AYARLARI</b>",
      "",
      ...ozetSatirlari(ayar),
      "",
      n ? `🎬 Sinema kurgusu bu sürede en çok ${n} yakın plan çeker, üretime yaklaşık ${n * YAKIN_PLAN_DK} dk ve ${para(n * YAKIN_PLAN_USD)} ekler.` : null,
      await tahmin(o, ayar),
      "Bundan sonra eklenen videolarda geçerli. Kuyruktaki videoyu kendi kartından değiştirirsin. Rastgele'de süreye ben karar veririm.",
    ],
    [
      ...Array.from({ length: Math.ceil(tuslar.length / 2) }, (_, i) => tuslar.slice(i * 2, i * 2 + 2)),
      [sesDugmesi(ayar), dugme("🎚 Ayar Takımları", "/takim")],
      farkli ? [dugme("↩️ Varsayılana Dön", "/video_ayar sifirla")] : null,
      [dugme("🪄 Yeni Video", "/kat_video"), dugme("⬅ Ayarlar", "/ayarlar")],
      [ANA],
    ]
  );
}

/** Tek ayarın seçenekleri. komut: seçimi uygulayan komutun başı; kuyruktaki işin anlatıcısı da bununla seçilir. */
export async function secenekEkrani(o, alan, secili, komut, geri, ust = "", ek = []) {
  const t = VIDEO_AYAR[alan];
  const tuslar = Object.entries(t.degerler).map(([k, d]) => dugme(`${k === String(secili) ? "✅ " : ""}${d.ad}`, `${komut} ${k}`));
  const enCok = tuslar.length > 5 || Object.values(t.degerler).some((d) => d.ne) ? 2 : 3;
  const aciklama = Object.values(t.degerler).filter((d) => d.ne).map((d) => `${d.ad}: ${d.ne}`);
  await ciz(
    o,
    [`<b>${t.ad}</b>`, ust || null, t.ne, ...(aciklama.length ? ["", ...aciklama] : [])],
    [...Array.from({ length: Math.ceil(tuslar.length / enCok) }, (_, i) => tuslar.slice(i * enCok, i * enCok + enCok)), ...ek, [geri, ANA]]
  );
}

/** Ayarın kendi ekranı; anlatıcınınkinde anlatanın cinsi, müzik ve klonlanan sesler de durur. */
function alanEkrani(o, ayar, alan, not = "") {
  const k = VIDEO_AYAR[alan].ust || alan;
  const satir = (alt) => Object.entries(VIDEO_AYAR[alt].degerler).map(([d, x]) => dugme(`${d === ayar[alt] ? "✅ " : ""}${x.ad}`, `/video_ayar ${alt} ${d}`));
  const ek = k === "anlatici" ? [satir("cins"), satir("muzik"), [dugme(`🎼 Kendi Müziğim${ayar.muzigim ? `: ${ayar.muzigim.ad}` : ""}`, "/muzigim")], [sesDugmesi(ayar), dugme("🗣 Okunuş Defteri", "/telaffuz")]] : [];
  return secenekEkrani(o, k, ayar[k], `/video_ayar ${k}`, dugme("⬅ Video Ayarları", "/video_ayar"), not, ek);
}

/** Kırktan çok tarz tek sayfada boğar: sekmeyle ayrılır, sekmenin örnek kareleri ekranın üstünde görünür. */
async function sihirbazEkrani(o, ayar, not = "", sekme = "") {
  const grup = Object.hasOwn(GRUPLAR, sekme) ? sekme : "gercek";
  const satir = (alan, komut) => Object.entries(VIDEO_AYAR[alan].degerler).map(([k, d]) => dugme(`${k === String(ayar[alan]) ? "✅ " : ""}${alan === "sure" ? `${k}s` : d.ad}`, `${komut} ${k} ${grup}`));
  const ikiser = (l) => Array.from({ length: Math.ceil(l.length / 2) }, (_, i) => l.slice(i * 2, i * 2 + 2));
  const sekmeler = Object.entries(GRUPLAR).map(([k, ad]) => dugme(`${k === grup ? "👉 " : ""}${ad}`, `/uret_sihirbaz ${k}`));
  const tarzlar = Object.entries(o.a.TARZLAR).filter(([, t]) => t.grup === grup).map(([k, t]) => dugme(t.ad, `/uret_tarz ${k}`));
  await ciz(
    o,
    [not ? `${not}\n` : null, "🎨 <b>TARZ SEÇ</b>", "", `Kalite: <b>${degerAdi("res", ayar.res)}</b> • ${ayar.sahne} sahne`, `Örnekler: <b>${GRUPLAR[grup]}</b>. Bir tarza dokun, o tarzda konular önereyim. Senaryo yazmak ücretsiz, pod açılmaz.`],
    [
      satir("yayin", "/uret_yayin"),
      satir("sure", "/uret_sure"),
      sekmeler.slice(0, 3),
      sekmeler.slice(3),
      ...(grup === "gercek" ? [[dugme("📖 Gerçekten Yaşanmış", "/uret_tarz yasanmis")]] : []),
      ...ikiser(tarzlar),
      [dugme("🎛 Bütün Ayarlar", "/video_ayar"), dugme("📸 Kahramanlarım", "/foto")],
      [dugme("⬅ Yeni Video", "/kat_video"), ANA],
    ],
    await ornekResmi(o.env, grup)
  );
}

async function yayinModuEkrani(o, secim, kapi) {
  const kapiSecimi = secim === "kapi" && ["ac", "kapat"].includes(kapi) ? kapi : "";
  if (kapiSecimi) await kapiYaz(o, kapiSecimi);
  const kapali = !(kapiSecimi ? kapiSecimi === "ac" : await kapiAcik(o));
  const yeni = /^(auto|otomatik)$/.test(secim) ? "auto" : /^(manuel|manual)$/.test(secim) ? "manuel" : secim === "takvim" ? "takvim" : "";
  if (yeni) await o.env.CHAT_MEMORY.put("yt_upload_mode", yeni);
  const mod = yeni || (await o.a.yayinModu(o.env));
  const kalan = kalanPlanNotu(mod, await o.a.kvGet(o.env, "yayin_plani", [], "json"));
  const sec = (k, ad) => dugme(`${k === mod ? "✅ " : ""}${ad}`, `/yayin_mod ${k}`);
  await ciz(
    o,
    [
      `🚀 <b>YAYIN MODU</b>: ${{ auto: "🟢 OTOMATİK", takvim: "🗓 TAKVİM", manuel: "⚪ MANUEL" }[mod]}`,
      "",
      "🟢 Otomatik: üretim bitince video sormadan herkese açılır.",
      "🗓 Takvim: gizli yüklenir, senin seçtiğin günlük saatlerin ilk boşunda kendiliğinden herkese açılır.",
      "⚪ Manuel: YouTube'a gizli yüklenir, sen onaylayınca herkese açılır.",
      "",
      `🛡 <b>Kalite Kapısı ${kapali ? "kapalı" : "açık"}.</b> ${kapali ? "Açarsan kusurlu çıkan video kendiliğinden yayınlanmaz, kusuru ve kareleriyle önce sana gelir." : "Kusurlu çıkan video gizli yüklenir, kusuru ve kareleriyle sana gelir. Kusursuz video seçtiğin gibi yayınlanır."}`,
      kalan ? `\n${kalan}` : null,
    ],
    [
      [sec("auto", "🟢 Otomatik"), sec("takvim", "🗓 Takvim"), sec("manuel", "⚪ Manuel")],
      mod === "takvim" ? [dugme("🗓 Takvimi ve Saatleri Aç", "/takvim")] : kalan ? [dugme("🗓 Takvimdekileri Gör", "/takvim"), bosaltTusu()] : null,
      [kapiTusu(!kapali)],
      [kalan ? null : dugme("🔔 Onay Bekleyenler", "/onaylar"), dugme("⬅ Ayarlar", "/ayarlar")].filter(Boolean), // en çok sekiz düğme
      [ANA],
    ]
  );
}

async function fabrikaEkrani(o, secim, adet, ikinci) {
  const { env, a } = o;
  let ek = {};
  if (/^(ac|on)$/.test(secim)) {
    await env.CHAT_MEMORY.put("otofabrika_kalan", String(Math.min(5, Math.max(1, Number(adet) || 1))));
    await env.CHAT_MEMORY.put("otofabrika_mode", "on");
    await uretimTakimi(o); // elle başlatılan üretim o günkü video ayarlarıyla yapılır
    ek = await a.fabrikaBaslat(o, ikinci === "ikinci", true);
  } else if (/^(kapat|off)$/.test(secim)) {
    await env.CHAT_MEMORY.put("otofabrika_mode", "off");
    await env.CHAT_MEMORY.put("otofabrika_kalan", "0");
  }
  await fabrikaCiz(o, ek);
}

/** pod: az önce açılmak istenen podun sonucu. */
export async function fabrikaCiz(o, { pod = null } = {}) {
  const { env, a } = o;
  const [mod, kalanHam, ayar, h, yazar, fikir] = await Promise.all([
    a.kvGet(env, "otofabrika_mode"), a.kvGet(env, "otofabrika_kalan", "0"), a.sihirbazAyar(env), pod ? null : hesap(o), pod ? {} : a.yazarDurumu(env, "fabrika"), fikirSatiri(o),
  ]);
  const kalan = mod === "on" ? Number(kalanHam) || 0 : 0;
  const gecerli = kalan ? await takimliAyar(env, a.kvGet, ayar) : ayar;
  const yaziliyor = kalan > 0 && yazar.suruyor && yazar.is.fabrika.ac;
  // İzin verilmiş ama pod kapalıysa hiçbir şey üretilmiyordur; "çalışıyor" demek yanıltır.
  const podAcik = pod ? pod.ok : !h || h.uretim.length > 0;
  await ciz(
    o,
    [
      "🏭 <b>OTO-FABRİKA</b>",
      `Durum: ${!kalan ? "⚪ kapalı" : yaziliyor ? `✍️ <b>senaryo yazılıyor, hazır olunca pod açılacak (${kalan} video)</b>` : podAcik ? `🟢 <b>çalışıyor, ${kalan} video daha üretecek</b>` : `🟡 <b>pod kapalı, ${kalan} video bekliyor</b>`}`,
      pod ? `Pod: ${pod.not}`.replace(/[<>&]/g, " ") : null,
      yaziliyor ? "⏱ Özenle yazılıyor, 3-7 dakika sürebilir. O sırada GPU ücreti yazmaz." : null,
      `Ayar: ${ayarOzeti(gecerli)}${gecerli.takim ? ` (🎚 ${e(gecerli.takim)})` : ""}`,
      "",
      `Fikri, senaryoyu ve promptları kendi yazar, videoları tek tek üretir. Seçtiğin adet bitince veya bakiye ${para(a.OTOFABRIKA_MIN_BAKIYE)} altına inince durur.`,
      fikir,
      "",
      "Kaç video üretsin? Önce ilk senaryo yazılır, hazır olunca pod açılır ve ücret yazmaya başlar.",
    ],
    [
      kalan && !podAcik && !yaziliyor ? [dugme(`▶️ Podu Aç, ${kalan} Videoyu Üret`, `/otofabrika ac ${kalan}`, "success")] : null,
      pod?.ikinci ? [dugme(pod.ikinci, `/otofabrika ac ${kalan} ikinci`)] : null,
      [1, 3, 5].map((n) => dugme(`▶️ ${n} video`, `/otofabrika ac ${n}`)),
      [...(kalan ? [dugme("🛑 Durdur", "/otofabrika kapat", "danger")] : []), dugme("🎛 Video Ayarları", "/video_ayar")],
      [dugme("✈️ Her Gün Kendiliğinden Üretsin", "/otopilot")],
      [dugme("⬅ Yeni Video", "/kat_video"), ANA],
    ]
  );
}

const KISAYOL = { "/uret_yayin": "yayin", "/uret_sure": "sure", "/uret_res": "res", "/uret_tts": "tts" };
const secenekler = (alan) => Object.values(VIDEO_AYAR[alan].degerler).map((d) => d.ad).join(", ");

/** Ayar komutuysa çalıştırıp true döner. */
export async function ayarKomutu(cmd, parts, o) {
  const [, p1 = "", p2 = "", p3 = ""] = parts.map((x) => x.toLowerCase());
  if (cmd === "/yayin_mod") await yayinModuEkrani(o, p1, p2);
  else if (cmd === "/otofabrika") await fabrikaEkrani(o, p1, p2, p3);
  else if (cmd === "/uret_sihirbaz" || Object.hasOwn(KISAYOL, cmd)) {
    const alan = KISAYOL[cmd];
    const ayar = await o.a.sihirbazAyar(o.env);
    const deger = alan && degerBul(alan, p1);
    if (alan && !deger) await sihirbazEkrani(o, ayar, `⚠️ ${VIDEO_AYAR[alan].ad} için seçenekler: ${secenekler(alan)}.`, p2);
    else await sihirbazEkrani(o, alan ? await ayarYaz(o, ayar, alan, deger) : ayar, "", alan ? p2 : p1);
  } else if (cmd === "/video_ayar") {
    let ayar = await o.a.sihirbazAyar(o.env);
    if (p1 === "sifirla") {
      for (const [k, t] of acikAyarlar()) ayar = await ayarYaz(o, ayar, k, t.varsayilan);
      await videoAyarEkrani(o, ayar, "✅ Bütün video ayarları varsayılana döndü.");
    } else if (!alanMi(p1)) await videoAyarEkrani(o, ayar);
    else if (!p2) await alanEkrani(o, ayar, p1);
    else {
      const deger = degerBul(p1, p2);
      if (!deger) await videoAyarEkrani(o, ayar, `⚠️ ${VIDEO_AYAR[p1].ad} için seçenekler: ${secenekler(p1)}.`);
      else {
        ayar = await ayarYaz(o, ayar, p1, deger);
        const not = `✅ ${VIDEO_AYAR[p1].ad}: ${degerAdi(p1, deger)}`;
        await (VIDEO_AYAR[p1].ust ? alanEkrani(o, ayar, p1, not) : videoAyarEkrani(o, ayar, not));
      }
    }
  } else return false;
  return true;
}
