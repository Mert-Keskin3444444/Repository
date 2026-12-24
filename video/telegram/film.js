/**
 * Uzun video: bitmiş bölümleri tek filmde birleştirir (/film). Bölümler yeniden ÜRETİLMEZ; pod, ağ diskindeki hazır
 * dosyaları uç uca ekler (video/otonom_film.py). Buradaki iş yalnız seçim ve metinler; pod açmaz, para harcamaz.
 *
 * Film kuyruğa "bolumler" alanı olan bir iş olarak girer ve kimliği "film_" ile başlar.
 */
import { kisa } from "./panel.js";

const HARIC = "film_haric";
const VARSAYILAN_GUN = 7;
const EN_COK_GUN = 30;
// Doğrulanmamış YouTube hesabı 15 dakikadan uzun video yükleyemez; bölümler yazılandan biraz uzun sürebilir.
const EN_COK_SN = 780;
const EN_COK_BOLUM = 30;
const TEKLIF_SAATI = 19;

const oku = (o, k, v = null) => o.a.kvGet(o.env, k, v, "json");
const gunSay = (x) => Math.min(EN_COK_GUN, Math.max(1, Math.round(Number(x)) || VARSAYILAN_GUN));
const sureYaz = (sn) => (sn < 60 ? `${sn} sn` : `${Math.floor(sn / 60)} dk${sn % 60 ? ` ${sn % 60} sn` : ""}`);
const bolumSn = (k) => Number(k.sure) || 15;
const topla = (d) => d.reduce((t, k) => t + bolumSn(k), 0);
const ist = () => new Date(Date.now() + 3 * 3600000);

/** Aynı dizinin bölümleri filmde art arda ve numara sırasıyla durur; dizi, ilk biten bölümünün yerinde başlar. */
export function hikayeSirasi(liste, secimler = []) {
  const bag = (k) => {
    const s = secimler.find((x) => x.id === k.id) || secimler.find((x) => x.baslik && x.baslik === k.baslik);
    return k.dizi ? { id: k.dizi.id, no: k.dizi.bolum } : s ? { id: `secim_${s.seri}`, no: s.bolum } : null;
  };
  const gorulen = new Set();
  return liste.flatMap((k) => {
    const b = bag(k);
    if (!b) return [k];
    if (gorulen.has(b.id)) return [];
    gorulen.add(b.id);
    return liste.filter((x) => bag(x)?.id === b.id).sort((x, y) => bag(x).no - bag(y).no);
  });
}

/** /tekrar ile yeniden üretilen video eskisiyle aynı bölümdür: ikisi birden filme girerse aynı hikâye iki kez oynar. */
const ayniBolum = (x, y) => (x.dizi && y.dizi ? x.dizi.id === y.dizi.id && x.dizi.bolum === y.dizi.bolum : Boolean(x.baslik) && x.baslik === y.baslik);
const yenisiVar = (secili, k) => secili.some((x) => x !== k && ayniBolum(x, k));

/** Son `gun` günün filme girebilecek bölümleri, eskiden yeniye. Sınırı aşarsa en eskiler, aynı bölümün önceki üretimi düşer. */
async function bolumler(o, gun) {
  const [gecmis, haric, secimler] = await Promise.all([oku(o, "uretim_gecmis", []), oku(o, HARIC, []), oku(o, "secimler", [])]);
  const adaylar = gecmis.filter((k) => k.durum !== "hata" && !String(k.id).startsWith("film_") && k.ts >= Date.now() - gun * 86400000).sort((x, y) => y.ts - x.ts).slice(0, EN_COK_BOLUM);
  const secili = [];
  let sigmayan = 0;
  for (const k of adaylar) {
    if (haric.includes(k.id) || yenisiVar(secili, k)) continue;
    if (topla(secili) + bolumSn(k) <= EN_COK_SN) secili.push(k);
    else sigmayan++;
  }
  return { hepsi: hikayeSirasi(adaylar.reverse(), secimler), secili: hikayeSirasi(secili.reverse(), secimler), haric, sigmayan };
}

const cogunluk = (secili, deger) => {
  const agirlik = {};
  for (const k of secili) agirlik[deger(k)] = (agirlik[deger(k)] || 0) + bolumSn(k);
  return Object.keys(agirlik).sort((x, y) => agirlik[y] - agirlik[x])[0];
};

async function filmEkrani(o, gun) {
  const { hepsi, secili, sigmayan } = await bolumler(o, gun);
  const icinde = new Set(secili.map((k) => k.id));
  const s = ["🎞 UZUN VİDEO", `Son ${gun} günün bölümleri yeniden üretilmeden tek filmde birleşir.`, ""];
  if (!hepsi.length) s.push("Bu sürede biten video yok.");
  hepsi.forEach((k, i) => s.push(`${icinde.has(k.id) ? "✅" : "▫️"} ${i + 1}. ${kisa(k.baslik, 60)} • ${bolumSn(k)} sn${yenisiVar(secili, k) ? " • yenisi filmde" : ""}`));
  if (secili.length) s.push("", `Film: ${secili.length} bölüm, yaklaşık ${sureYaz(topla(secili))}. Bölümü çıkarmak veya geri almak için numarasına dokun.`);
  if (sigmayan) s.push(`ℹ️ ${sigmayan} eski bölüm sığmadı: film en çok ${EN_COK_SN / 60} dakika olabilir.`);
  if (secili.length < 2) s.push("", "Film için en az 2 bölüm gerekiyor.");
  const numaralar = hepsi.flatMap((k, i) => (!icinde.has(k.id) && yenisiVar(secili, k) ? [] : [{ text: `${icinde.has(k.id) ? "✅" : "▫️"} ${i + 1}`, callback_data: `/film_sec ${k.id} ${gun}` }]));
  await o.a.tgRender(o.env.TELEGRAM_BOT_TOKEN, o.chatId, o.messageId, s.join("\n"), {
    inline_keyboard: [
      ...Array.from({ length: Math.ceil(numaralar.length / 5) }, (_, i) => numaralar.slice(i * 5, i * 5 + 5)),
      ...(secili.length >= 2 ? [[{ text: `🎞 Filmi Hazırla (${secili.length} bölüm)`, callback_data: `/film_kur ${gun}`, style: "success" }]] : []),
      [7, 14, 30].map((g) => ({ text: `${g === gun ? "✅ " : ""}${g} gün`, callback_data: `/film ${g}` })),
      [{ text: "📋 Kuyruk", callback_data: "/kuyruk" }, { text: "🏠 Ana Ekran", callback_data: "/panel" }],
    ],
  });
}

/** Başlık, açıklama, etiket ve ilk yorum. Yapay zekâ yanıt vermezse bölüm adlarından kurulan düz metin kalır. */
async function filmMetni(o, secili, isler) {
  const { a } = o;
  const adlar = secili.map((k) => String(k.baslik));
  const yedek = {
    baslik: kisa(`${adlar.at(-1)} ve ${adlar.length - 1} hikâye daha`, 95),
    aciklama: `Bu filmde ${adlar.length} kısa hikâye arka arkaya: ${adlar.slice(0, 5).join(", ")}${adlar.length > 5 ? " ve diğerleri" : ""}. Sizin favoriniz hangisi oldu?`,
    etiketler: ["kısafilm", "hikaye", "animasyon"],
    ilk_yorum: "En çok hangi hikâyeyi sevdiniz? Yazın, devamını çekelim.",
  };
  const ai = await a.groqJson(
    o.env,
    "Milyonluk bir YouTube kanalının metin yazarısın. Türkçen kusursuz ve doğaldır, yanıltıcı başlık yazmazsın. SADECE geçerli JSON döndür.",
    `Aşağıdaki ${adlar.length} kısa hikâye tek uzun videoda birleşti:\n${adlar.map((x, i) => `${i + 1}. ${x}${isler[i]?.seslendirmeler ? `: ${kisa(isler[i].seslendirmeler.join(" "), Math.min(260, Math.floor(4500 / adlar.length)))}` : ""}`).join("\n")}\n\n` +
      'JSON: {"baslik": 35-70 karakterlik, hikâyelerin ortak duygusunu veya en merak uyandıranını öne çıkaran tek Türkçe başlık (hashtag ve tamamı büyük harf yok), ' +
      '"aciklama": 2-3 cümle, birden çok hikâye olduğunu söylesin ve bir soruyla bitsin (bölüm listesi ve hashtag yazma, onları sistem ekler), "hashtagler": 5 etiket, "ilk_yorum": hikâyelerden belirli birine değinen 1-2 samimi cümle}. Listede olmayan hiçbir şeyden söz etme.',
    {
      maxTokens: 900,
      temperature: 0.7,
      butce: 10000,
      gecerli: (p) => {
        const baslik = a.tekSatir(p?.baslik).replace(/\s*#\S+/g, "").trim();
        const aciklama = a.tekSatir(p?.aciklama).replace(/\s*#\S+/g, "").trim();
        const ilk_yorum = a.tekSatir(p?.ilk_yorum);
        if (baslik.length < 8 || baslik.length > 95 || aciklama.length < 40 || ilk_yorum.length < 10) return null;
        const etiketler = [...new Set((Array.isArray(p.hashtagler) ? p.hashtagler : []).map((h) => String(h).replace(/[^\p{L}\p{N}_]/gu, "")).filter(Boolean))].slice(0, 6);
        return { baslik, aciklama: aciklama.slice(0, 800), etiketler: etiketler.length ? etiketler : yedek.etiketler, ilk_yorum: ilk_yorum.slice(0, 400) };
      },
    }
  );
  return ai || yedek;
}

async function filmKur(o, gun) {
  const { env, a } = o;
  const de = (metin, tuslar) => a.tgRender(env.TELEGRAM_BOT_TOKEN, o.chatId, o.messageId, metin, { inline_keyboard: tuslar });
  const geri = [{ text: "🎞 Bölümleri Seç", callback_data: `/film ${gun}` }, { text: "📋 Kuyruk", callback_data: "/kuyruk" }];
  const bekleyen = (await a.kuyrukOku(env)).find((k) => k.bolumler && !k.hazir_video);
  if (bekleyen) return de(`⚠️ Kuyrukta zaten bir film var: ${bekleyen.baslik}. Yenisi için önce onu üret veya sil.`, [[{ text: "🎞 O Filmi Aç", callback_data: `/is ${bekleyen.id}` }], geri]);
  const { secili, haric } = await bolumler(o, gun);
  if (secili.length < 2) return de(`⚠️ Son ${gun} günde film için en az 2 bitmiş bölüm gerekiyor, şu an ${secili.length} var.`, [geri]);
  const isler = await Promise.all(secili.map((k) => oku(o, `is_yedek:${k.id}`)));
  const metin = await filmMetni(o, secili, isler);
  // Yalnız yüklemesi yinelenen videonun dosyası ilk işin adını taşır; pod'a gerçek yol verilir.
  const liste = secili.map((k, i) => ({ id: String(k.id), baslik: k.baslik, ...(isler[i]?.hazir_video ? { dosya: isler[i].hazir_video } : {}) }));
  const film = {
    id: `film_${Date.now().toString(36)}`,
    konu: `Uzun video: ${secili.length} bölüm`,
    ...metin,
    bolumler: liste,
    sure: topla(secili),
    cozunurluk: cogunluk(secili, (k) => k.res || "720p60"),
    yayin_turu: cogunluk(secili, (k) => (k.tur === "video" ? "video" : "short")),
    tts: "yok",
    tarih: new Date().toISOString().slice(0, 16).replace("T", " "),
  };
  // Metin yazılırken kuyruk değişmiş olabilir: yazmadan hemen önce yeniden okunur.
  const kuyruk = await a.kuyrukOku(env);
  if (kuyruk.length >= 30) return de("⚠️ Kuyruk dolu (30 iş). Önce birkaçını üret veya sil.", [geri]);
  await env.CHAT_MEMORY.put("uret_kuyruk", JSON.stringify([...kuyruk, film]));
  if (haric.length) await env.CHAT_MEMORY.delete(HARIC).catch(() => {});
  await de(
    `✅ FİLM KUYRUĞA EKLENDİ (sıra ${kuyruk.length + 1})\n🎞 ${film.baslik}\n${liste.length} bölüm • yaklaşık ${sureYaz(film.sure)} • ${film.yayin_turu === "video" ? "🖥 yatay" : "📱 dikey"}\n\n${film.aciklama}\n${film.etiketler.map((h) => `#${h}`).join(" ")}\n\n💬 İlk yorum: ${film.ilk_yorum}\n\n` +
      "Bölümler hazır olduğu için pod yalnız birleştirip yükler. Kuyrukta başka iş varsa sırayla yapılır.",
    [[{ text: "▶️ Podu Aç ve Birleştir", callback_data: "/uret_baslat" }], [{ text: "✏️ Aç ve Düzenle", callback_data: `/is ${film.id}` }, { text: "🗑 Sil", callback_data: `/uret_sil ${film.id}` }], [{ text: "📋 Kuyruk", callback_data: "/kuyruk" }]]
  );
}

/** Film komutuysa çalıştırıp true döner. */
export async function filmKomutu(cmd, parts, o) {
  if (cmd === "/film") await filmEkrani(o, gunSay(parts[1]));
  else if (cmd === "/film_kur") await filmKur(o, gunSay(parts[1]));
  else if (cmd === "/film_sec") {
    const haric = await oku(o, HARIC, []);
    const yeni = haric.includes(parts[1]) ? haric.filter((x) => x !== parts[1]) : [...haric, parts[1]].slice(-100);
    await o.env.CHAT_MEMORY.put(HARIC, JSON.stringify(yeni), { expirationTtl: EN_COK_GUN * 86400 });
    await filmEkrani(o, gunSay(parts[2]));
  } else return false;
  return true;
}

/** Pazar akşamı haftanın bölümlerinden film önerir: yalnız düğme gönderir, kuyruğa eklemez, pod açmaz. */
export async function filmZamanlayici(o) {
  const t = ist();
  if (t.getUTCDay() !== 0 || t.getUTCHours() !== TEKLIF_SAATI) return;
  const gun = t.toISOString().slice(0, 10);
  if ((await o.a.kvGet(o.env, "film_teklif")) === gun) return;
  await o.env.CHAT_MEMORY.put("film_teklif", gun, { expirationTtl: 8 * 86400 });
  const { secili } = await bolumler(o, VARSAYILAN_GUN);
  if (secili.length < 3 || (await o.a.kuyrukOku(o.env)).some((k) => k.bolumler)) return;
  await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    text: `🎞 HAFTANIN FİLMİ\nBu hafta ${secili.length} bölüm bitti (yaklaşık ${sureYaz(topla(secili))}). Tek uzun videoda birleştireyim mi?`,
    reply_markup: { inline_keyboard: [[{ text: "🎞 Bölümlere Bak", callback_data: `+/film ${VARSAYILAN_GUN}` }]] },
  });
}
