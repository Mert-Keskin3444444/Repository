/**
 * Bul (/bul <söz>): botun ekranlarında, üretilen videolarda, kuyrukta, fikir defterinde, dizilerde, kahramanlarda ve ürünlerde arar.
 * "takvim nerede?" ve "bul: kedi" de çalışır. Hiçbir şeyi değiştirmez; her sonuç kendi ekranını açan düğmedir. Büyük küçük harf, Türkçe işaret ve sondaki ek fark etmez.
 *
 * Yeni ekran EKRANLAR'a bir satırla girer: [komut, düğmedeki ad, yazılabilecek öteki sözler]. Asistanın açtığı her ekran burada da
 * olmalıdır (tests/bul_worker.test.mjs karşılaştırır).
 */
import { ANA, ciz, dugme, e, gecmisOku, kisa, tarih } from "./panel.js";

const EKRANLAR = [
  ["/kat_video", "🪄 Yeni Video", "film yap üret başlat"],
  ["/kuyruk", "📋 Kuyruk", "sıra bekleyen iş üretim"],
  ["/gecmis", "🎞 Üretilenler", "geçmiş biten eski videolar"],
  ["/otopilot", "✈️ Otopilot", "kendiliğinden otomatik zamanlama saat kota bütçe aralıksız her gün"],
  ["/otofabrika", "🏭 Oto-Fabrika", "seri üretim art arda birkaç video"],
  ["/fikir", "💡 Fikir Defteri", "konu not defter aklıma gelen"],
  ["/plan", "🗓 Haftalık Plan", "gelecek hafta konuları program gün gün"],
  ["/gunler", "🎉 Özel Günler", "bayram yılbaşı sevgililer anneler günü"],
  ["/ilham", "🔭 İlham Kanalları", "beğendiğim örnek rakip kanal patlayan video"],
  ["/trend", "🔥 Gündem", "trend bugün konuşulan popüler"],
  ["/dizi", "📺 Dizi", "bölüm devam sezon aynı kahraman"],
  ["/konusma", "🎭 Konuşmalı Dizi", "diyalog karakterler konuşur"],
  ["/secim", "🅰️ Seçmeli Video", "etkileşimli izleyici seçer son"],
  ["/oylar", "🗳 Oylar", "seçmeli yorum oyu sonuç"],
  ["/film", "🎞 Uzun Video", "derleme birleştir kısaları tek film"],
  ["/foto", "⭐ Kahramanlarım", "fotoğraf evcil hayvan oyuncak çizim karakter sakla"],
  ["/tanitim", "🛍 Ürün Tanıtımı", "reklam ürün satış mağaza"],
  ["/video_ayar", "🎛 Video Ayarları", "süre kalite çözünürlük tarz biçim dikey yatay 4k açılış sonu başta fragman"],
  ["/takim", "🎚 Ayar Takımları", "ayar kaydet sakla hazır takım geç profil"],
  ["/altyazi", "🔤 Altyazı Stili", "yazı renk font"],
  ["/imza", "✍️ Kanal İmzası", "köşedeki yazı logo filigran kanal adı abone ol etiketi"],
  ["/sesim", "🎙 Ses Klonlama", "kendi sesim anlatıcı kayıt klon"],
  ["/muzigim", "🎼 Kendi Müziğim", "müzik şarkı fon parça ekle yükle"],
  ["/telaffuz", "🗣 Okunuş Defteri", "yanlış okunan ad telaffuz söyleyiş müzik düzeyi"],
  ["/kat_yt", "📺 Yayın", "youtube yayınlama"],
  ["/yayin_mod", "🚀 Yayın Modu", "otomatik onay gizli herkese açık kalite kapısı kusurlu video"],
  ["/takvim", "🗓 Yayın Takvimi", "saat zamanla planla sıra"],
  ["/onaylar", "🔔 Onay Bekleyenler", "onayla yayınla bekleyen"],
  ["/videolar", "📺 YouTube Videolarım", "kanaldaki videolar sil gizle başlık değiştir"],
  ["/yorumlar", "💬 Yorumlar", "yanıt cevap izleyici"],
  ["/yorum konular", "💡 İzleyici Ne İstiyor", "yorumlardan konu istek öneri"],
  ["/basliklar", "✏️ Yeni Başlık", "az izlenen başlık değiştir öneri"],
  ["/acilis", "🎣 Başka Açılış", "giriş ilk sahne iki açılış dene tutan izleyici kaçıyor"],
  ["/ceviri", "🌍 8 Dile Çeviri", "ingilizce ispanyolca almanca dil altyazı yabancı dünya"],
  ["/listeler", "📚 Oynatma Listeleri", "playlist liste"],
  ["/vitrin", "🏠 Kanal Sayfam", "açıklama anahtar kelime tanıtım videosu filmi fragman hakkında"],
  ["/sosyal", "👥 Bağlı Hesaplar", "sosyal medya tiktok instagram reels hesap bağla ikinci kanal telegram kanalı grubu ingilizce ispanyolca almanca sesli sürüm"],
  ["/karne", "🏅 Karne", "haftalık aylık rapor ne tutuyor en çok izlenen"],
  ["/istatistik", "📊 İstatistik", "izlenme abone sayı grafik"],
  ["/inceleme", "🔎 Video İncelemeleri", "kalite not puan kusur hata"],
  ["/kazanc", "💵 Para Kazanma Yolu", "gelir ortaklık hedef abone saat"],
  ["/rapor", "📈 Günlük Rapor", "özet bugün"],
  ["/bakiye", "💰 Bakiye", "para dolar ücret harcama yükle"],
  ["/podlar", "🖥 Podlar", "vds sunucu makine kapat durdur"],
  ["/yeni_pod", "➕ Yeni Pod", "vds sunucu aç kirala"],
  ["/sil_liste", "🗑 Pod Sil", "vds sunucu kaldır"],
  ["/kapanma", "⏱ Pod Kapanma Süresi", "boşta bekleme vds kapanma dakika"],
  ["/link", "🔗 Poddaki Videolar", "indir dosya bağlantı"],
  ["/ayarlar", "⚙️ Ayarlar", "seçenek değiştir"],
  ["/bildirimler", "🔔 Bildirimler", "haber mesaj sustur"],
  ["/sessiz", "🌙 Sessiz Saatler", "gece mesaj ötmesin sustur uyku"],
  ["/key", "🔑 Key'ler", "giriş kullanıcı admin kurucu süre kim kullanıyor davet üye"],
  ["/anahtarlar", "🔑 Bağlantı Anahtarları", "groq runpod token şifre api"],
  ["/youtube_bagla", "📺 YouTube'u Bağla", "oturum yenile giriş kanal bağlantı"],
  ["/yedek", "💾 Yedek", "geri yükle kaydet dosya"],
  ["/sistem", "🩺 Sistem", "sağlık durum hata çalışıyor mu"],
  ["/onarim", "🧰 Hata Defteri", "onar bozuk sorun"],
  ["/site", "🌐 Site", "web panel tarayıcı bağlantı"],
  ["/rehber", "🧭 Rehber", "nereden başlarım sırada ne var kurulum"],
  ["/yenilikler", "🆕 Yenilikler", "son eklenen yeni özellikler ne eklendi neler değişti"],
  ["/devir", "📘 Tek Başına Kullanma", "disk kirası bakiye yedek bot susarsa ne yapmalı"],
  ["/nerede", "📍 Nerede Kaldık", "ne oluyor şu an son durum"],
  ["/ozellikler", "🧩 Özelliklerim", "botun kendi yazdığı yeni özellik hatırlatıcı"],
  ["/yardim", "📖 Bütün Komutlar", "yardım komut liste neler yapabilir"],
  ["/panel", "🏠 Ana Ekran", "panel menü başlangıç"],
];
/** [komut, ad]: ekran görüntüsü yardımı bunlardan birini açar. */
export const ekranListesi = EKRANLAR.map(([komut, ad]) => [komut, ad]);
export const bulunanKomutlar = new Set(EKRANLAR.map(([komut]) => komut));

const EKRAN_SAYISI = 6, KAYIT_SAYISI = 8;
const ISTEM = "🔎 Ne arıyorsun?";
const IM = { ı: "i", ş: "s", ğ: "g", ç: "c", ö: "o", ü: "u", â: "a", î: "i", û: "u" };
const sade = (x) => String(x || "").toLocaleLowerCase("tr").replace(/[ışğçöüâîû]/g, (h) => IM[h]);
const sozleri = (x) => sade(x).match(/[\p{L}\d]+/gu) || [];
const BOS = new Set(["bul", "bana", "nerede", "nerde", "nasil", "ekrani", "ekran", "ve", "ile", "bir", "bu", "su", "icin", "mi", "mu", "goster", "ac"]);

/** Aranan sözün bütün parçaları metinde geçiyorsa ne kadar iyi geçtiği, yoksa 0. Uzun sözün sonundaki ek fark edebilir: "yorumlarım" ile "yorumlar". */
export function eslesme(aranan, metin) {
  const sozler = sozleri(metin);
  let toplam = 0;
  for (const a of aranan) {
    const kok = a.slice(0, Math.max(4, a.length - 3));
    const p = Math.max(0, ...sozler.map((s) => (s === a ? 3 : s.startsWith(a) ? 2 : (a.length > 4 && s.startsWith(kok)) || (s.length > 2 && a.startsWith(s) && a.length - s.length < 4) ? 1 : 0)));
    if (!p) return 0;
    toplam += p;
  }
  return toplam;
}
const enIyiler = (liste, aranan, metni, adet) =>
  liste.map((x) => ({ x, p: eslesme(aranan, metni(x)) })).filter((y) => y.p).sort((a, b) => b.p - a.p).slice(0, adet).map((y) => y.x);

async function ara(o, soz) {
  const { env, a } = o, oku = (k) => a.kvGet(env, k, [], "json").then((x) => x || []);
  const hepsi = sozleri(soz), aranan = hepsi.filter((x) => !BOS.has(x)).slice(0, 8);
  if (!aranan.length) aranan.push(...hepsi.slice(0, 8));
  if (!aranan.length) return sor(o);
  const [kuyruk, gecmis, fikirler, diziler, kahramanlar, urunler] = await Promise.all([a.kuyrukOku(env), gecmisOku(o), oku("fikirler"), oku("diziler"), oku("kahramanlar"), oku("urunler")]);
  // Ekranın adında geçen söz, yalnız öteki sözlerinde geçenden öndedir.
  const ekranlar = EKRANLAR.map((x) => ({ x, p: 2 * eslesme(aranan, x[1]) + eslesme(aranan, `${x[1]} ${x[2]}`) })).filter((y) => y.p).sort((x, y) => y.p - x.p).slice(0, EKRAN_SAYISI).map((y) => y.x);
  const kayitlar = [
    ...enIyiler(kuyruk, aranan, (k) => `${k.baslik} ${k.konu || ""}`, 3).map((k) => ["⏳", k.baslik || k.konu, `/is ${k.id}`, "kuyrukta"]),
    ...enIyiler(gecmis, aranan, (k) => k.baslik, 5).map((k) => ["🎬", k.baslik, `/kayit ${k.id}`, tarih(k.ts).slice(0, 5)]),
    ...enIyiler(diziler, aranan, (d) => d.ad, 2).map((d) => ["📺", d.ad, `/dizi_ac ${d.id}`, "dizi"]),
    ...enIyiler(kahramanlar, aranan, (k) => k.ad, 2).map((k) => ["⭐", k.ad, `/foto ac ${k.id}`, "kahraman"]),
    ...enIyiler(urunler, aranan, (u) => u.ad, 2).map((u) => ["🛍", u.ad, `/tanitim ac ${u.id}`, "ürün"]),
    ...enIyiler(fikirler, aranan, (f) => f.metin, 3).map((f) => ["💡", f.metin, `/fikir ac ${f.id}`, "fikir"]),
  ].slice(0, KAYIT_SAYISI);
  const var_ = ekranlar.length || kayitlar.length;
  await ciz(
    o,
    [
      `🔎 <b>${e(kisa(soz, 60))}</b>`,
      var_ ? null : "\nBuna uyan bir ekran, video ya da kayıt bulamadım. Daha kısa bir sözle dene.",
      kayitlar.length ? "" : null,
      ...kayitlar.map(([im, ad, , ne], i) => `<b>${i + 1}.</b> ${im} ${e(kisa(ad, 90))} <i>(${ne})</i>`),
      ekranlar.length ? "\nBuna uyan ekranlar aşağıda." : null,
    ],
    [
      ...[0, 4].map((i) => kayitlar.slice(i, i + 4).map(([im, , komut], n) => dugme(`${im} ${i + n + 1}`, komut))).filter((s) => s.length),
      ...[0, 2, 4].map((i) => ekranlar.slice(i, i + 2).map(([komut, ad]) => dugme(ad, komut))).filter((s) => s.length),
      [dugme("🔎 Yeniden Ara", "/bul"), var_ ? ANA : dugme("📖 Bütün Komutlar", "/yardim")],
    ]
  );
}

const sor = (o) =>
  o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    text: `${ISTEM}\nBu mesaja yanıt olarak yaz: bir ekranın adı, bir videonun başlığı ya da konusundan bir söz.`,
    reply_markup: { force_reply: true, input_field_placeholder: "Örn: takvim, kedi, bakiye" },
  });

/** Arama istemine verilen yanıt ya da "bul: kedi" diye yazılan mesaj; değilse false. */
export async function bulYaniti(o, istem, metin) {
  if (metin.startsWith("/")) return false;
  const soz = String(istem || "").startsWith(ISTEM) ? metin : metin.match(/^\s*bul\s*:\s*(\S.*)$/isu)?.[1];
  if (!soz) return false;
  await ara(o, soz.slice(0, 200));
  return true;
}
/** "takvim nerede?" diye sorulan söz bir ekranın adıysa o ekranlar; değilse false, sohbet yanıtlar. */
export async function neredeYaniti(o, metin) {
  const soz = metin.match(/^(.{3,40}?)\s+(?:nerede|nerde|nereden\s+(?:açılıyor|açılır|yapılıyor|yapılır|ayarlanıyor|ayarlanır|değişiyor|değiştirilir))\s*\??$/iu)?.[1];
  if (!soz || !EKRANLAR.some(([, ad]) => eslesme(sozleri(soz), ad))) return false;
  await ara(o, soz);
  return true;
}

export async function bulKomutu(cmd, parts, o) {
  if (cmd !== "/bul") return false;
  const soz = parts.slice(1).join(" ").trim();
  await (soz ? ara(o, soz.slice(0, 200)) : sor(o));
  return true;
}
