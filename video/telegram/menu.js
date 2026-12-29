/**
 * Menüler. Ana ekranda yalnız günlük işler durur; gerisi üç yerin altındadır: Yeni Video, Yayın, Ayarlar. Yeni bir özelliğin düğmesi ana
 * ekrana değil bunlardan birine girer, bir ekranda en çok sekiz seçenek olur (tests/panel_worker.test.mjs sayar).
 */
import { ANA, ayarlar, ciz, dugme, e, kanalOku, kisa, para, saatAdi } from "./panel.js";
import { sessizAdi } from "./sessiz.js";
import { anaKanalYaz, PLATFORMLAR } from "./sosyal_platform.js";

const oku = (o, k, v) => o.a.kvGet(o.env, k, v, "json");
const OZEL = [
  ["🔥 Gündem", "/trend", "bugün konuşulanlardan özgün fikir"],
  ["📺 Dizi", "/dizi", "aynı kahramanla bölüm bölüm"],
  ["🎭 Konuşmalı Dizi", "/konusma", "kişiler ekranda konuşur"],
  ["🅰️🅱️ Seçmeli Video", "/secim", "sonunu izleyici seçer"],
  ["🎞 Uzun Video", "/film", "bölümleri tek filmde birleştirir"],
  ["🛍 Ürün Tanıtımı", "/tanitim", "ürününün fotoğrafından reklam videosu"],
];
const ikiserli = (tuslar) => Array.from({ length: Math.ceil(tuslar.length / 2) }, (_, i) => tuslar.slice(i * 2, i * 2 + 2));

const yeniVideo = (o) =>
  ciz(
    o,
    ["🪄 <b>YENİ VİDEO</b>", "", "🎲 <b>Rastgele</b>: konuya, tarza ve süreye ben karar veririm.", "✍️ <b>Kendi Konum</b>: konuyu sen yazarsın, gerisi benden.", "📸 <b>Fotoğraf gönder</b>: evcil hayvanın, oyuncağın ya da çizimin filmin kahramanı olur.", "✈️ <b>Otopilot</b>: seçtiğin saatlerde kendiliğinden üretir.", "💡 <b>Fikir Defteri</b>: aklına geleni yaz, sırası gelince videosu olur.", "🎚 <b>Ayarlar ve Takımlar</b>: süre, kalite ve ses ayarlarını adla sakla, tek dokunuşla geç.", "", "<i>Düz yazman da yeter: \"kayıp yıldızı arayan robotu anlatan video yap\"</i>"],
    [[dugme("🎲 Rastgele", "/uret_rastgele", "primary"), dugme("✍️ Kendi Konum", "/uret_konu")], [dugme("🎨 Tarz Seç", "/uret_sihirbaz"), dugme("✨ Özel Videolar", "/ozel")], [dugme("✈️ Otopilot", "/otopilot"), dugme("💡 Fikir Defteri", "/fikir")], [dugme("🎚 Ayarlar ve Takımlar", "/takim"), ANA]]
  );

const ozelVideolar = (o) =>
  ciz(o, ["✨ <b>ÖZEL VİDEOLAR</b>", "", ...OZEL.map(([ad, , ne]) => `${ad}: ${ne}`)], [...ikiserli(OZEL.map(([ad, komut]) => dugme(ad, komut))), [dugme("⬅ Yeni Video", "/kat_video"), ANA]]);

/** Asıl kanalın kayıtlı adı; daha hiç yazılmadıysa bir kez YouTube'dan okunur. */
async function anaKanalAdi(o) {
  const kayitli = await oku(o, "sosyal_ana", null);
  if (kayitli) return kayitli;
  const kanal = await o.a.ytAccessToken(o.env).then((token) => token && kanalOku(o, token)).catch(() => null);
  if (kanal) await anaKanalYaz(o.env, kanal);
  return { ad: kanal?.ad || "ana kanalın", ts: 0 };
}

/** Biten videoya ne olur: yayın modu → söz. */
export const MODLAR = { auto: "hemen herkese açılır", takvim: "takvimdeki saatinde açılır", manuel: "gizli yüklenir, sen onaylarsın" };
async function yayin(o) {
  const [gecmis, plan, mod, { hesaplar = [] }, ana, nobet] = await Promise.all([oku(o, "uretim_gecmis", []), oku(o, "yayin_plani", []), o.a.yayinModu(o.env), oku(o, "sosyal_hesap", {}), anaKanalAdi(o), oku(o, "nobetci", {})]);
  // Nöbetçi saatte bir bakar: "kapalı" dediğinden sonra yeniden bağlanan kanal kopuk yazılmaz.
  const bagli = [{ platform: "youtube", ad: ana.ad, kopuk: nobet.youtube === "kapali" && nobet.ts > ana.ts }, ...hesaplar.filter((h) => !h.ana)];
  const onay = gecmis.filter((k) => k.durum === "onay").length;
  await ciz(
    o,
    [
      "📺 <b>YAYIN</b>",
      "",
      `Biten video: <b>${MODLAR[mod]}</b>`,
      onay ? `🔔 Onayını bekleyen: <b>${onay} video</b>` : null,
      plan.length ? `🗓 Sırada: <b>${plan.length} video</b>` : null,
      "",
      "👥 <b>Bağlı hesapların</b>",
      ...bagli.map((h) => `${PLATFORMLAR[h.platform].simge} ${e(kisa(h.ad, 40))}${h.kopuk ? " ⚠️ bağlantısı kopmuş" : ""}`),
    ],
    [
      onay ? [dugme(`🔔 Onay Bekleyen (${onay})`, "/onaylar", "success")] : null,
      [dugme("🗓 Yayın Takvimi", "/takvim"), dugme("🚀 Yayın Modu", "/yayin_mod")],
      [dugme("📺 YouTube Videolarım", "/videolar"), dugme("🎞 Üretilenler", "/gecmis")],
      [dugme("📲 Sosyal Medya", "/sosyal"), dugme("📊 İstatistik ve Karne", "/istatistik")],
      [ANA],
    ]
  );
}

async function bildirimler(o) {
  const ay = await ayarlar(o);
  await ciz(
    o,
    ["🔔 <b>BİLDİRİMLER</b>", "", `🗞 Günlük rapor: <b>${saatAdi(ay.rapor)}</b>`, `⏰ Üretim hatırlatması: <b>${saatAdi(ay.hatirlat)}</b>`, `💰 Düşük bakiye uyarısı: <b>${ay.uyari ? `${para(ay.uyari)} altında` : "kapalı"}</b>`, `🌙 Sessiz saatler: <b>${sessizAdi()}</b>`],
    [[dugme("🌙 Sessiz Saatler", "/sessiz")], [dugme("🗞 Günlük Rapor", "/rapor_ayar"), dugme("⏰ Hatırlatma", "/hatirlat")], [dugme("💰 Bakiye Uyarısı", "/uyari"), dugme("💾 Haftalık Yedek", "/yedek")], [dugme("⬅ Ayarlar", "/ayarlar"), ANA]]
  );
}

const EKRANLAR = { "/kat_video": yeniVideo, "/ozel": ozelVideolar, "/kat_yt": yayin, "/yayin": yayin, "/bildirimler": bildirimler };

export async function menuKomutu(cmd, _parts, o) {
  if (!Object.hasOwn(EKRANLAR, cmd)) return false;
  await EKRANLAR[cmd](o);
  return true;
}
