/**
 * Rehber (/rehber): neyin kurulu olduğunu, sırada ne olduğunu ve açılmamış özellikleri tek ekranda gösterir; her eksik adımın düğmesi vardır.
 * Hiçbir şeyi kendisi açmaz. Yeni özellik ISTERSEN'e bir satırla girer.
 */
import { otopilotAyari } from "./otopilot.js";
import { ANA, baglanti, ciz, cubuk, dugme, gecmisOku, hesap } from "./panel.js";

const AZ_BAKIYE = 2;
const EN_COK_TUS = 4;

/** [tamamsa yazılan, değilse yazılan, ne işe yaradığı, [düğme, komut ya da adres], tamam mı: null bilinmiyor demektir, adım gösterilmez] */
const KURULUM = [
  ["YouTube kanalın bağlı", "YouTube kanalını bağla", "Biten videolar kanalına yüklenir.", ["📺 YouTube'u Bağla", "/youtube_bagla"], (d) => d.youtube],
  ["Üretim için bakiyen var", "Bakiye yükle", `Videoyu çizen kiralık bilgisayarın ücreti buradan ödenir, ${AZ_BAKIYE} doların altında üretim yarıda kalabilir.`, ["💳 Bakiye Yükle", "https://www.runpod.io/console/user/billing"], (d) => (d.bakiye === null ? null : d.bakiye >= AZ_BAKIYE)],
  ["Yayında videon var", "İlk videonu yap", "Konuyu yaz ya da bana bırak.", ["🪄 Yeni Video", "/kat_video"], (d) => d.gecmis.some((k) => k.durum === "yayinda")],
  ["Biten video kendiliğinden yayınlanıyor", "Yayını kendiliğinden yap", "Şu an her video senin onayını bekliyor. Hemen ya da seçtiğin saatte açılabilir.", ["🚀 Yayın Modu", "/yayin_mod"], (d) => d.mod !== "manuel"],
];
const ISTERSEN = [
  ["TikTok ya da Instagram bağlı", "TikTok ve Instagram'ı bağla", "Aynı video oralara da başlığı ve etiketiyle gider.", ["📲 Sosyal Medya", "/sosyal"], (d) => d.hesaplar.some((h) => ["tiktok", "instagram"].includes(h.platform))],
  ["Otopilot açık", "Otopilotu aç", "Seçtiğin saatlerde, verdiğin bütçe kadar kendiliğinden üretir. Para harcar, bu yüzden yalnız sen açarsın.", ["✈️ Otopilot", "/otopilot"], (d) => d.otopilot],
  ["Fikir defterinde fikrin var", "Fikir defterine yaz", "Aklına geleni yaz, sırası gelince filme dönüşsün.", ["💡 Fikir Defteri", "/fikir"], (d) => d.fikirler.length > 0],
  ["Kendi kahramanın var", "Kendi kahramanını yap", "Evcil hayvanının, oyuncağının ya da bir çizimin fotoğrafını gönder, film olsun.", ["📸 Kahramanların", "/foto"], (d) => d.kahramanlar.length > 0],
  ["Videoları senin sesin anlatıyor", "Videoları kendi sesinle anlat", "Bir kez 10 saniyelik metin okuman yeter.", ["🎙 Kendi Sesin", "/sesim"], (d) => Boolean(d.ses?.acik)],
  ["Yabancı dilde sesli sürüm açık", "Yabancı dilde sesli sürümü aç", "Bağlı bir hesabın dilini İngilizce, İspanyolca ya da Almanca seç, aynı video oraya o dilde anlatımla gitsin.", ["🗣 Yabancı Dilde Sürüm", "/sosyal"], (d) => (d.hesaplar.length ? d.hesaplar.some((h) => h.dil) : null)],
];

async function durum(o) {
  const oku = (k, v) => o.a.kvGet(o.env, k, v, "json");
  const [yt, h, gecmis, mod, sosyal, otopilot, fikirler, kahramanlar, ses] = await Promise.all([
    o.a.ytOturum(o.env), hesap(o), gecmisOku(o), o.a.yayinModu(o.env), oku("sosyal_hesap", {}), otopilotAyari(o), oku("fikirler", []), oku("kahramanlar", []), oku("sesim", null),
  ]);
  return { youtube: yt.token ? true : yt.kapali ? false : null, bakiye: h?.bakiye ?? null, gecmis, mod, hesaplar: (sosyal.hesaplar || []).filter((x) => !x.ana), otopilot: otopilot.acik, fikirler, kahramanlar, ses };
}

async function rehberEkrani(o) {
  const d = await durum(o);
  const [kurulum, istersen] = [KURULUM, ISTERSEN].map((liste) => liste.map(([var_, yok, ne, tus, bak]) => ({ var_, yok, ne, tus, tamam: bak(d) })).filter((x) => x.tamam !== null));
  const satir = (x) => (x.tamam ? `✅ ${x.var_}` : `⬜ <b>${x.yok}</b>\n     ${x.ne}`);
  const eksik = [...kurulum, ...istersen].filter((x) => !x.tamam), hazir = kurulum.filter((x) => x.tamam).length;
  // Aynı ekranı açan iki adım tek düğmedir.
  const tuslar = eksik.map((x) => x.tus).filter((t, i, hepsi) => hepsi.findIndex((y) => y[1] === t[1]) === i).slice(0, EN_COK_TUS).map(([ad, yer]) => (yer.startsWith("/") ? dugme(ad, yer) : baglanti(ad, yer)));
  await ciz(
    o,
    [
      "🧭 <b>REHBER</b>",
      hazir === kurulum.length ? "Kurulum tamam, bot tek başına çalışmaya hazır." : `Kurulum: ${cubuk(hazir / kurulum.length, 8)} ${hazir}/${kurulum.length}`,
      "",
      ...kurulum.map(satir),
      "",
      "<b>İstersen</b>",
      ...istersen.map(satir),
      "",
      "Komut bilmen gerekmez: ne istediğini yaz ya da sesli söyle, yaparım. Bir yerde takılırsan ekran görüntüsünü at, neye basacağını söylerim.",
    ],
    [
      ...Array.from({ length: Math.ceil(tuslar.length / 2) }, (_, i) => tuslar.slice(i * 2, i * 2 + 2)),
      [dugme("🆕 Yenilikler", "/yenilikler"), dugme("📘 Tek Başına Kullanma", "/devir")],
      [dugme("📖 Bütün Komutlar", "/yardim"), ANA],
    ]
  );
}

/** Rehber komutuysa çalıştırıp true döner. */
export async function rehberKomutu(cmd, _parts, o) {
  if (cmd !== "/rehber") return false;
  await rehberEkrani(o);
  return true;
}
