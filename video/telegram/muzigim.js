/**
 * Kendi müziğim (/muzigim): Mert'in sohbete attığı müzik, videolarda anlatımın altında kütüphane müziğinin yerine çalar.
 *
 * Dosya Telegram'da durur, burada yalnız kimliği saklanır (foto.js gibi). İş müziğin kimliğini taşır, pod dosyayı /kuyruk_api/muzik adresinden
 * alır. Dosya gelmezse, bozuksa ya da bu arada silindiyse kütüphane müziği çalar ve nedeni videonun notuna yazılır (otonom_audio.muzik_sec).
 */
import { VIDEO_AYAR } from "./ayar.js";
import { ANA, ciz, dugme, e, tarih } from "./panel.js";
import { kaydi } from "./sesim.js";

const KAYIT = "muzigim"; // { secili, liste: [{ id, ad, sn, ts, dosya: [tür, Telegram dosya kimliği] }] }; secili boşsa kütüphane müziği çalar
const ISTEM = "🎼 MÜZİK EKLE", AD_ISTEMI = "✏️ MÜZİĞİN ADI • #";
const EN_COK = 10, AD_BOYU = 24;
const EN_BUYUK = 20 * 1024 * 1024; // Telegram botlara daha büyük dosya indirtmez
const EN_AZ_SN = 5; // tek sahneden kısa parça durmadan başa döner
const OKUMA_SN = 24; // ses klonlamada okunan metin en çok bu kadar sürer (sesim.js); daha uzunu müzik olabilir
const KURAL = "⚠️ Müzik senin olsun ya da kullanım hakkın bulunsun, yoksa YouTube videoyu kapatabilir ya da gelirini kesebilir.";

const oku = async (o) => (await o.a.kvGet(o.env, KAYIT, null, "json")) || { secili: "", liste: [] };
const yaz = (o, x) => o.env.CHAT_MEMORY.put(KAYIT, JSON.stringify(x));
const bul = (x, id) => x.liste.find((m) => m.id === id);
const sure = (sn) => (sn ? `${Math.floor(sn / 60)}:${String(sn % 60).padStart(2, "0")}` : "");

/** Yeni videolarda çalacak müzik, işe yazılacak hâliyle { id, ad }; kütüphane müziği çalıyorsa undefined. */
export async function muzigimSecili(env, kvGet) {
  const x = await kvGet(env, KAYIT, null, "json"), m = x && bul(x, x.secili);
  return m && { id: m.id, ad: m.ad };
}

async function listeEkrani(o, x, not = "") {
  const s = bul(x, x.secili);
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🎼 <b>KENDİ MÜZİĞİM</b>",
      "",
      x.liste.length ? `Videolarda çalan: <b>${s ? `🎼 ${e(s.ad)}` : "🤖 hikâyeye göre seçtiğim müzik"}</b>` : "Bir müzik dosyası at, videolarında anlatımın altında o çalsın.",
      "Konuşma sürerken kendiliğinden kısılır. Uzun müziğin en uygun yerini seçerim, kısası eksiz tekrar eder.",
      "",
      KURAL,
    ],
    [
      ...x.liste.map((m) => [dugme(`${m === s ? "✅" : "🎼"} ${m.ad}${m.sn ? ` • ${sure(m.sn)}` : ""}`, `/muzigim parca ${m.id}`)]),
      x.liste.length < EN_COK ? [dugme("➕ Müzik Ekle", "/muzigim ekle", x.liste.length ? undefined : "primary")] : null,
      s ? [dugme("🤖 Hazır Müziğe Dön", "/muzigim kapat")] : null,
      [dugme("⬅ Anlatıcı", "/video_ayar anlatici"), ANA],
    ]
  );
}

async function parcaEkrani(o, x, m, not = "") {
  const acik = x.secili === m.id;
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      `🎼 <b>${e(m.ad)}</b>`,
      "",
      `Durum: <b>${acik ? "🟢 yeni videolarında çalıyor" : "⚪ kapalı"}</b>`,
      `Eklendi: ${tarih(m.ts)}${m.sn ? ` • ${sure(m.sn)}` : ""}`,
      "",
      KURAL,
    ],
    [
      [acik ? dugme("⚪ Kapat", "/muzigim kapat") : dugme("🟢 Videolarımda Çalsın", `/muzigim ac ${m.id}`, "success")],
      [dugme("▶️ Dinle", `/muzigim dinle ${m.id}`), dugme("✏️ Ad Ver", `/muzigim ad ${m.id}`)],
      [dugme("🗑 Sil", `/muzigim sil ${m.id}`, "danger")],
      [dugme("⬅ Müzikler", "/muzigim"), ANA],
    ]
  );
}

const DOLU = `⚠️ En çok ${EN_COK} müzik saklanır. Yenisi için önce birini sil.`;

/** /muzigim [ekle|kapat|parca|ac|dinle|ad|sil] [müzik] */
export async function muzigimKomutu(cmd, parts, o) {
  if (cmd !== "/muzigim") return false;
  const ne = String(parts[1] || "").toLowerCase(), x = await oku(o), m = bul(x, parts[2]);
  const gonder = (metod, veri) => o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, metod, { chat_id: o.chatId, ...veri });
  if (ne === "ekle" && x.liste.length < EN_COK)
    await gonder("sendMessage", {
      text: `${ISTEM}\nMüzik dosyasını bu mesaja yanıt olarak gönder: MP3, M4A, WAV, FLAC ya da OGG, en çok 20 MB.\n\n${KURAL}`,
      reply_markup: { force_reply: true, input_field_placeholder: "Ataç simgesinden dosyayı seç" },
    });
  else if (ne === "ekle") await listeEkrani(o, x, DOLU);
  else if (ne === "kapat") {
    const yeni = { ...x, secili: "" };
    if (x.secili) await yaz(o, yeni);
    await listeEkrani(o, yeni, "✅ Yeni videoların müziğini yine ben seçerim.");
  } else if (!m || !["parca", "ac", "dinle", "ad", "sil"].includes(ne)) await listeEkrani(o, x, parts[2] && !m ? "⚠️ Bu müzik silinmiş." : "");
  else if (ne === "dinle") {
    const [tur, dosya] = m.dosya;
    await gonder(`send${tur}`, { [tur.toLowerCase()]: dosya, caption: `🎼 ${m.ad}`, reply_markup: { inline_keyboard: [[dugme("⬅ Müziğe Dön", `+/muzigim parca ${m.id}`)]] } });
  } else if (ne === "ad")
    await gonder("sendMessage", {
      text: `${AD_ISTEMI}${m.id}\nŞu anki adı: ${m.ad}\n\nYeni adını bu mesaja yanıt olarak yaz (en çok ${AD_BOYU} harf).`,
      reply_markup: { force_reply: true, input_field_placeholder: "Örnek: Kanal müziğim" },
    });
  else if (ne === "sil") {
    const yeni = { secili: x.secili === m.id ? "" : x.secili, liste: x.liste.filter((k) => k !== m) };
    await yaz(o, yeni);
    await listeEkrani(o, yeni, `✅ ${e(m.ad)} silindi.${x.secili === m.id ? " Yeni videoların müziğini yine ben seçerim." : ""}`);
  } else {
    const yeni = ne === "ac" ? { ...x, secili: m.id } : x, { kv } = VIDEO_AYAR.muzik;
    if (ne === "ac") {
      await yaz(o, yeni);
      if ((await o.a.kvGet(o.env, kv)) === "yok") await o.env.CHAT_MEMORY.put(kv, VIDEO_AYAR.muzik.varsayilan); // "müziksiz" açıkken hiç duyulmazdı
    }
    await parcaEkrani(o, yeni, m, ne === "ac" ? "✅ Bundan sonra eklenen videolarda bu müzik çalar." : "");
  }
  return true;
}

// ───────── Gelen dosya ─────────
const olmadi = (o, neden) => ciz(o, [`⚠️ ${neden}`], [[dugme("➕ Yeniden Dene", "/muzigim ekle", "primary")], [dugme("⬅ Müzikler", "/muzigim"), ANA]]);
const temizAd = (x) => [...String(x || "").replace(/[<>_\s]+/g, " ").trim()].slice(0, AD_BOYU).join("").trim();

/** İsteme yanıt verilmeden atılan dosya müzik mi: yazısında müzik geçer ya da şarkı gibi uzun ve etiketlidir. Telefonun ses kaydı m4a gelir, söz sayılır. */
const muzikMi = (msg, ses) =>
  !msg.voice && (/müzi[kğ]/iu.test(msg.caption || "") || (ses.duration > OKUMA_SN && (Boolean(ses.performer) || /mpeg|mp3|flac|wav/i.test(ses.mime_type || ""))));

/** Müzik ekleme ya da ad verme isteminin yanıtıysa, ya da sohbete atılmış bir müzikse işler. */
export async function muzigimYaniti(o, msg) {
  const istem = String(msg?.reply_to_message?.text || ""), [tur, ses] = kaydi(msg || {});
  if (String(msg?.text || "").startsWith("/")) return false;
  if (istem.startsWith(AD_ISTEMI)) await adVer(o, istem.slice(AD_ISTEMI.length).split("\n")[0].trim(), msg.text);
  else if (istem.startsWith(`${ISTEM}\n`) && !ses) await olmadi(o, "O mesaja müzik dosyasıyla yanıt ver.");
  else if (ses && (istem.startsWith(`${ISTEM}\n`) || (!istem && muzikMi(msg, ses)))) await ekle(o, tur, ses);
  else return false;
  return true;
}

async function ekle(o, tur, ses) {
  const x = await oku(o);
  if (x.liste.length >= EN_COK) return listeEkrani(o, x, DOLU);
  if (ses.file_size > EN_BUYUK) return olmadi(o, "Dosya 20 MB'den büyük, Telegram bana indirtmiyor. MP3 olarak gönder.");
  if (ses.duration && ses.duration < EN_AZ_SN) return olmadi(o, `Müzik en az ${EN_AZ_SN} saniye olsun.`);
  const ts = Date.now(), adlar = x.liste.map((m) => m.ad);
  const ad = temizAd(ses.title || String(ses.file_name || "").replace(/\.\w{2,4}$/, "")) || Array.from({ length: EN_COK }, (_, i) => `${i + 1}. Müzik`).find((k) => !adlar.includes(k));
  const m = { id: ts.toString(36), ad, sn: ses.duration || 0, ts, dosya: [tur, ses.file_id] };
  const yeni = { ...x, liste: [...x.liste, m] };
  await yaz(o, yeni);
  await parcaEkrani(o, yeni, m, "✅ Müziklerine eklendi. Yeni videolarında çalsın istersen aşağıdan aç.");
}

async function adVer(o, id, metin) {
  const x = await oku(o), m = bul(x, id), ad = temizAd(metin);
  if (!m) return listeEkrani(o, x, "⚠️ Bu müzik silinmiş.");
  if (!ad) return parcaEkrani(o, x, m, "⚠️ Adı yazıyla gönder.");
  m.ad = ad;
  await yaz(o, x);
  await parcaEkrani(o, x, m, "✅ Adı değişti.");
}

/** Podun istediği dosya, Telegram'dan geldiği gibi akar. */
export async function muzigimDosyasi(o, id) {
  const m = bul(await oku(o), id), { env, a } = o;
  const yol = m && (await a.tgCall(env.TELEGRAM_BOT_TOKEN, "getFile", { file_id: m.dosya[1] }).catch(() => null))?.result?.file_path;
  // Hata yutulur: adresinde botun anahtarı var, hata defterine düşmesin.
  const r = yol && (await fetch(`https://api.telegram.org/file/bot${env.TELEGRAM_BOT_TOKEN}/${yol}`, { signal: AbortSignal.timeout(60000) }).catch(() => null));
  return r?.ok ? new Response(r.body, { headers: { "Content-Type": "application/octet-stream" } }) : new Response("müzik yok", { status: m ? 502 : 404 });
}

// ───────── Tek videonun müziği: kuyruktaki iş (/is_muzik) ve Çizmeden Düzelt aynı ekranı kullanır ─────────
const DUZEY = { oto: "normal", kisik: "🔉 kısık", yok: "🔇 yok" }; // VIDEO_AYAR.muzik değerlerinin satır içi adları
export const HAZIR = "hazir"; // kütüphane müziği
export const muzikDuzeyiMi = (x) => Object.hasOwn(DUZEY, x);
/** { muzik: düzey, muzik_kayit } taşıyan işin müziği tek satırda. */
export const muzikAdi = ({ muzik = "oto", muzik_kayit: k } = {}) => (!k || muzik === "yok" ? DUZEY[muzik] : [`🎼 ${k.ad}`, muzik !== "oto" && DUZEY[muzik]].filter(Boolean).join(", "));

/** Seçilen parçanın işe yazılacak hâli: hazır müzikte undefined, silinmişse null. */
export async function parcaBul(o, id) {
  if (id === HAZIR) return undefined;
  const m = bul(await oku(o), id);
  return m ? { id: m.id, ad: m.ad } : null;
}

export async function muzikEkrani(o, is, komut, geri, ust) {
  const { liste } = await oku(o), { muzik = "oto", muzik_kayit } = is, parca = muzik_kayit?.id || HAZIR;
  const parcaTusu = (id, ad) => [dugme(`${muzik !== "yok" && id === parca ? "✅ " : ""}${ad}`, `${komut} parca:${id}`)];
  await ciz(
    o,
    ["🎵 <b>BU VİDEONUN MÜZİĞİ</b>", "", ust, `Şu an: <b>${e(muzikAdi(is))}</b>`, "", "Seçim yalnız bu videoya uygulanır, anlatım ve ortam sesleri aynı kalır."],
    [
      Object.entries(VIDEO_AYAR.muzik.degerler).map(([k, d]) => dugme(`${k === muzik ? "✅ " : ""}${d.ad}`, `${komut} ${k}`)),
      ...(liste.length || muzik_kayit ? [parcaTusu(HAZIR, "🤖 Hikâyeye Göre Seçilen")] : []),
      ...liste.map((m) => parcaTusu(m.id, `🎼 ${m.ad}`)),
      [dugme(liste.length ? "🎼 Müziklerim" : "🎼 Kendi Müziğini Ekle", "/muzigim")],
      [geri, ANA],
    ]
  );
}

/** Kuyruktaki işin seçimi: { degistir(is), not }. */
export async function isMuzigiSec(o, deger) {
  if (muzikDuzeyiMi(deger)) return { degistir: (is) => void (deger === "oto" ? delete is.muzik : (is.muzik = deger)), not: `✅ Müzik: ${VIDEO_AYAR.muzik.degerler[deger].ad}` };
  const k = await parcaBul(o, deger.replace(/^parca:/, ""));
  if (k === null) return { not: "⚠️ Bu müzik silinmiş." };
  return {
    degistir: (is) => {
      if (is.muzik === "yok") delete is.muzik;
      if (k) is.muzik_kayit = k;
      else delete is.muzik_kayit;
    },
    not: `✅ Müzik: ${k ? `🎼 ${e(k.ad)}` : "🤖 hikâyeye göre seçerim"}`,
  };
}
