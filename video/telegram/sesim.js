/**
 * Ses klonlama (/sesim): sesin sahibi ekrandaki metni bir kez okur, seçilince sonraki videoları o ses anlatır. Birden çok ses saklanır.
 *
 * Metnin içinde sahibinin izni de var ve okunduğu yazıya dökülerek doğrulanır. Bu yüzden kayıt nasıl gelirse gelsin alınır (sesli mesaj, ses
 * dosyası, iletilmiş kayıt), ama başkasının konuşmasından kesilmiş ses klonlanamaz; motora kayıtla verilen söz de (video/otonom_tts.py
 * kayit_sozu) doğru olur. Kayıt KV'de durur, iş yalnız sözü ve kimliği taşır; pod sesi /kuyruk_api/sesim adresinden alır. Silinen sesin
 * kuyruktaki işlerini hazır anlatıcı okur.
 *
 * "Klonu Dene": pod, video üretmeden önce o sesle kısa bir hikâye okuyup sohbete yollar (video/otonom_sesim.py ornek_yap). Podu yalnız Mert'in
 * bastığı düğme açar; açmazsa örnek, ilk video üretilirken hazırlanır.
 */
import { ANA, ciz, dugme, e, tarih } from "./panel.js";

const AYAR = "sesim"; // { acik, secili, sesler: [{ id, ad, soz, sn, ts, dosya: [tür, Telegram dosya kimliği], istek: örneğin istendiği an, ornek: örneğin dosya kimliği }] }
const KAYIT = "sesim_kayit"; // ham bayt; ilk sesin kaydı bu adla, ötekiler sonuna kimliği eklenerek durur
const ILK = "1"; // tek ses saklanan günlerden kalan kayıt
const ISTEM = "🎤 SES EKLE", AD_ISTEMI = "✏️ SESİN ADI • #";
const OKUNACAK = "Merhaba, bu ses benim ve videolarda kullanılmasına izin veriyorum. Size öyle bir hikâye anlatacağım ki, inanamayacaksınız! Hazır mısınız? O zaman arkanıza yaslanın, başlıyoruz.";
const EN_COK_SES = 5, AD_BOYU = 24;
const EN_AZ_SN = 9, EN_COK_SN = 24, EN_BUYUK = 3000000; // motor, baştaki ve sondaki sessizlik atılınca saniyede 7-24 harf dışında kalan okumayı kullanmaz (otonom_audio.kendi_kaydi)
const TUTMA = 0.8; // okunan metnin en az bu kadarı duyulmalı
const KURAL = "🔒 Yalnız kendi sesin ya da sana izin veren kişinin sesi eklenir. Ünlü birinin sesi eklenmez.";

const kelimeler = (x) => String(x || "").toLocaleLowerCase("tr").replaceAll("â", "a").match(/[\p{L}\p{N}]+/gu) || [];

/** Söylenmesi gerekenin ne kadarı aynı sırayla duyuldu: 0-1. */
export function sozTutuyor(beklenen, duyulan) {
  const a = kelimeler(beklenen), b = kelimeler(duyulan);
  let satir = Array(b.length + 1).fill(0);
  for (const x of a) satir = b.reduce((yeni, y, j) => [...yeni, x === y ? satir[j] + 1 : Math.max(yeni[j], satir[j + 1])], [0]);
  return satir[b.length] / Math.max(a.length, b.length, 1);
}

const kayitAdi = (id) => (id === ILK ? KAYIT : `${KAYIT}_${id}`);
async function oku(env, kvGet) {
  const x = await kvGet(env, AYAR, null, "json");
  if (x?.sesler) return x;
  return x ? { acik: Boolean(x.acik), secili: ILK, sesler: [{ id: ILK, ad: "Kendi Sesim", soz: x.soz, sn: x.sn, ts: x.ts }] } : { acik: false, secili: "", sesler: [] };
}
const yaz = (env, x) => (x.sesler.length ? env.CHAT_MEMORY.put(AYAR, JSON.stringify(x)) : env.CHAT_MEMORY.delete(AYAR));
const bul = (x, id) => x.sesler.find((s) => s.id === (id || x.secili));
const anlatan = (x) => (x.acik ? bul(x) : undefined);

/** { acik, secili, sesler: [{ id, ad }] } */
export const kayitliSesler = oku;

/** Videoları anlatacak ses: işe yazılacak { soz, ses } ve ekranda görünen adı; hazır anlatıcı seçiliyse undefined. */
export async function sesimSozu(env, kvGet) {
  const s = anlatan(await oku(env, kvGet));
  return s && { soz: s.soz, ses: s.id, ad: s.ad };
}

// ───────── Kuyruktaki tek video: genel ayar değişmeden ona ayrı ses (/is_anlatici, panel.js) ─────────
/** Videonun anlatıcı ekranındaki düğme; eklenmiş ses yoksa ya da videoda kişiler konuşuyorsa null. */
export const isSesDugmesi = async (o, is, komut) => (is.konusanlar || !(await oku(o.env, o.a.kvGet)).sesler.length ? null : [dugme("🎤 Klon Ses Seç", `${komut} klon`)]);

export async function isSesEkrani(o, is, komut) {
  const { sesler } = await oku(o.env, o.a.kvGet), s = sesler.find((x) => x.id === is.anlatici_kayit?.ses);
  await ciz(
    o,
    ["🎤 <b>BU VİDEONUN SESİ</b>", "", `🎬 ${e(is.baslik || is.konu)}`, `Şu an: <b>${s ? `🎤 ${e(s.ad)}` : "🤖 hazır anlatıcı"}</b>`, "", "Seçim yalnız bu videoya uygulanır."],
    [...sesler.map((x) => [dugme(`${x === s ? "✅" : "🎤"} ${x.ad}`, `${komut} klon:${x.id}`)]), is.anlatici_kayit ? [dugme("🤖 Hazır Anlatıcı", `${komut} klon:`)] : null, [dugme("⬅ Geri", komut), ANA]]
  );
}

/** Seçileni işe yazar ve kartta görünecek notu döndürür. */
export async function isSesiSec(o, id, yaz) {
  const s = id && (await oku(o.env, o.a.kvGet)).sesler.find((x) => x.id === id);
  if (id && !s) return "⚠️ Bu ses artık kayıtlı değil.";
  await yaz(s ? { soz: s.soz, ses: s.id } : undefined);
  return `✅ Anlatan: ${s ? `🎤 ${e(s.ad)}` : "🤖 hazır anlatıcı"}`;
}

/** Podun okuyacağı örnekler. sure verilirse yalnız son o kadar ms içinde istenenler. */
export async function bekleyenOrnekler(env, kvGet, sure = Infinity) {
  return (await oku(env, kvGet)).sesler.filter((s) => s.istek && Date.now() - s.istek < sure).map((s) => ({ ses: s.id, soz: s.soz, an: s.istek }));
}

async function listeEkrani(o, x, not = "") {
  const s = anlatan(x);
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🎤 <b>SES KLONLA</b>",
      "",
      x.sesler.length ? `Videoları anlatan: <b>${s ? `🎤 ${e(s.ad)}` : "🤖 hazır anlatıcı"}</b>` : "Kısa bir metin okunur, sonraki videoların hikâyesini o ses anlatır.",
      x.sesler.length ? "Seçmek, dinlemek ya da silmek için sese dokun." : "Ses mesajı da olur, ses dosyası da.",
      "",
      "Ses, video üretilirken kendiliğinden klonlanır; ayrıca VDS açman gerekmez. Konuşmalı videolarda kişiler kendi sesleriyle konuşur.",
      "",
      KURAL,
    ],
    [
      ...x.sesler.map((k) => [dugme(`${k === s ? "✅" : "🎤"} ${k.ad}`, `/sesim ses ${k.id}`)]),
      x.sesler.length < EN_COK_SES ? [dugme("➕ Ses Ekle", "/sesim kaydet", x.sesler.length ? undefined : "primary")] : null,
      s ? [dugme("🤖 Hazır Anlatıcıya Dön", "/sesim kapat")] : null,
      [dugme("⬅ Anlatıcı", "/video_ayar anlatici"), ANA],
    ]
  );
}

async function sesEkrani(o, x, s, not = "") {
  const acik = anlatan(x) === s;
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      `🎤 <b>${e(s.ad)}</b>`,
      "",
      `Durum: <b>${acik ? "🟢 videolarını bu ses anlatıyor" : "⚪ kapalı"}</b>`,
      `Kayıt: ${s.sn ? `${s.sn} sn • ` : ""}${tarih(s.ts)}`,
      s.istek ? "⏳ Klon örneği sırada: VDS açıkken hazırlanıp buraya gelir." : null,
      "",
      "Seçtiğin anlatıcı havası o zaman yalnız müziği belirler.",
    ],
    [
      [acik ? dugme("⚪ Kapat", "/sesim kapat") : dugme("🟢 Videoları Bu Ses Anlatsın", `/sesim ac ${s.id}`, "success")],
      [s.ornek ? dugme("🔊 Klonu Dinle", `/sesim ornek ${s.id}`) : dugme("🔊 Klonu Dene", `/sesim dene ${s.id}`), ...(s.dosya ? [dugme("▶️ Kaydı Dinle", `/sesim dinle ${s.id}`)] : [])],
      [dugme("✏️ Ad Ver", `/sesim ad ${s.id}`), dugme("🗑 Sil", `/sesim sil ${s.id}`, "danger")],
      [dugme("⬅ Sesler", "/sesim"), ANA],
    ]
  );
}

async function deneEkrani(o, x, s) {
  if (!s.istek) {
    s.istek = Date.now();
    await yaz(o.env, x);
  }
  const n = (await o.a.kuyrukOku(o.env)).length;
  await ciz(
    o,
    [
      "🔊 <b>KLONU DENE</b>",
      "",
      `VDS açılınca <b>${e(s.ad)}</b> klonlanır, kısa bir hikâye okur ve ses buraya gelir.`,
      n ? `Kuyruktaki ${n} video da ardından üretilir.` : "Kuyrukta video yok: örnek gelince VDS kendini kapatır.",
      "",
      "Şimdi açmazsan örnek, ilk videon üretilirken kendiliğinden hazırlanır.",
    ],
    [[dugme("▶️ VDS'i Aç ve Dene", "/uret_baslat", "success")], [dugme("⬅ Sese Dön", `/sesim ses ${s.id}`), ANA]]
  );
}

/** Podun okuduğu örnek (ogg) ya da okuyamadıysa nedeni ({ hata }). Telegram'a gidemezse false: pod yeniden yollar. */
export async function sesimOrnegi(o, id, istek) {
  const { env, a } = o, x = await oku(env, a.kvGet), s = x.sesler.find((k) => k.id === id);
  if (!s) return true; // bu arada silinmiş
  const reply_markup = { inline_keyboard: [[dugme(anlatan(x) === s ? "🎤 Bu Ses" : "🟢 Videoları Bu Ses Anlatsın", `+/sesim ${anlatan(x) === s ? "ses" : "ac"} ${id}`)]] };
  if (String(istek.headers.get("content-type")).includes("json")) {
    const { hata } = await istek.json().catch(() => ({}));
    await a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: `⚠️ ${s.ad} için klon örneği hazırlanamadı: ${String(hata || "neden bilinmiyor").slice(0, 200)}`, reply_markup });
  } else {
    const form = new FormData();
    form.append("chat_id", String(o.chatId));
    form.append("voice", new Blob([await istek.arrayBuffer()], { type: "audio/ogg" }), "klon.ogg");
    form.append("caption", `🔊 ${s.ad}: klonun sesi. Videoların hikâyesini böyle anlatır.`);
    form.append("reply_markup", JSON.stringify(reply_markup));
    const r = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendVoice`, { method: "POST", body: form, signal: AbortSignal.timeout(20000) }).then((y) => y.json()).catch(() => null);
    if (!r?.ok) return false;
    s.ornek = r.result?.voice?.file_id || r.result?.audio?.file_id;
  }
  delete s.istek;
  await yaz(env, x);
  return true;
}

/** Ses klonlama komutuysa çalıştırıp true döner. */
export async function sesimKomutu(cmd, parts, o) {
  if (cmd !== "/sesim") return false;
  const { env, a } = o, is = String(parts[1] || "").toLowerCase();
  const gonder = (metod, veri) => a.tgCall(env.TELEGRAM_BOT_TOKEN, metod, { chat_id: o.chatId, ...veri });
  const x = await oku(env, a.kvGet), s = bul(x, parts[2]);
  if (is === "kaydet") {
    if (x.sesler.length >= EN_COK_SES) return listeEkrani(o, x, `⚠️ En çok ${EN_COK_SES} ses saklanır. Yenisi için önce birini sil.`).then(() => true);
    await gonder("sendMessage", {
      text: `${ISTEM}\nSesin sahibi aşağıdaki metni sessiz bir yerde, telefonu bir karış uzakta tutup cümle aralarında kısacık durarak okusun. Bu mesaja sesli mesajla yanıt ver ya da kaydın dosyasını gönder. Yakının sana kaydedip yolladıysa o mesajı bana iletmen de yeter.\n\n${KURAL} İzin cümlesi duyulmayan kayıt alınmaz.\n\n${OKUNACAK}`,
      reply_markup: { force_reply: true, input_field_placeholder: "Mikrofona basılı tut ve oku" },
    });
    return true;
  }
  if (is === "kapat") {
    const yeni = { ...x, acik: false };
    if (x.acik) await yaz(env, yeni);
    await listeEkrani(o, yeni, "✅ Videoları yine hazır anlatıcılar okuyacak.");
    return true;
  }
  if (!s || !["ses", "ac", "dinle", "dene", "ornek", "ad", "sil"].includes(is)) {
    await listeEkrani(o, x, is && is !== "ses" && !s ? "⚠️ Bu ses silinmiş." : "");
    return true;
  }
  const [tur, dosya] = is === "dinle" ? s.dosya || [] : is === "ornek" && s.ornek ? ["Voice", s.ornek] : [];
  if (tur) await gonder(`send${tur}`, { [tur.toLowerCase()]: dosya, caption: `${is === "ornek" ? "🔊 Klonun sesi" : "🎤 Kayıt"}: ${s.ad}`, reply_markup: { inline_keyboard: [[dugme("⬅ Sese Dön", `+/sesim ses ${s.id}`)]] } });
  else if (is === "dene") await deneEkrani(o, x, s);
  else if (is === "ad") {
    await gonder("sendMessage", {
      text: `${AD_ISTEMI}${s.id}\nŞu anki adı: ${s.ad}\n\nYeni adını bu mesaja yanıt olarak yaz (en çok ${AD_BOYU} harf).`,
      reply_markup: { force_reply: true, input_field_placeholder: "Örnek: Annemin sesi" },
    });
  } else if (is === "sil") {
    const yeni = { acik: x.acik && s.id !== x.secili, secili: s.id === x.secili ? "" : x.secili, sesler: x.sesler.filter((k) => k !== s) };
    await env.CHAT_MEMORY.delete(kayitAdi(s.id));
    await yaz(env, yeni);
    await listeEkrani(o, yeni, `✅ ${e(s.ad)} silindi.${anlatan(x) === s ? " Videoları yine hazır anlatıcılar okur." : ""}`);
  } else {
    const yeni = is === "ac" ? { ...x, acik: true, secili: s.id } : x;
    if (is === "ac") await yaz(env, yeni);
    await sesEkrani(o, yeni, s, is === "ac" ? "✅ Bundan sonra eklenen videoları bu ses anlatacak." : "");
  }
  return true;
}

/** Mesajdaki ses kaydı: [Telegram türü, dosya]. */
export const kaydi = (msg) => (msg.voice ? ["Voice", msg.voice] : msg.audio ? ["Audio", msg.audio] : sesDosyasi(msg) ? ["Document", msg.document] : []);
export const sesDosyasi = (msg) => (/^audio\//.test(msg?.document?.mime_type || "") || /\.(?:mp3|m4a|wav|flac|ogg|opus|aac)$/i.test(msg?.document?.file_name || "") ? msg.document : null);

const olmadi = async (o, neden) => {
  await ciz(o, [`⚠️ ${neden}`], [[dugme("🎤 Yeniden Dene", "/sesim kaydet", "primary")], [dugme("⬅ Sesler", "/sesim"), ANA]]);
  return true;
};

/** Ses ekleme ya da ad verme isteminin yanıtıysa işler. yaziyaDok: (file_id) → { text, error }. */
export async function sesimYaniti(o, msg, yaziyaDok) {
  const istem = String(msg?.reply_to_message?.text || "");
  if (String(msg?.text || "").startsWith("/")) return false;
  if (istem.startsWith(AD_ISTEMI)) return adVer(o, istem.slice(AD_ISTEMI.length).split("\n")[0].trim(), msg.text);
  if (!istem.startsWith(`${ISTEM}\n`)) return false;
  const [, ses] = kaydi(msg);
  if (!ses) return olmadi(o, "O mesaja sesli mesajla ya da ses dosyasıyla yanıt ver.");
  const uygunsuz = boyu(ses);
  if (uygunsuz) return olmadi(o, uygunsuz);
  const { text: duyulan, error } = await yaziyaDok(ses.file_id).catch(() => ({}));
  if (!duyulan) return olmadi(o, `Ses yazıya dökülemedi, kaydetmedim: ${e(String(error || "yanıt yok").slice(0, 120))}`);
  return sesiEkle(o, msg, duyulan);
}

/** İsteme yanıt verilmeden gelen (iletilmiş ya da dosya olarak atılmış) kayıt: metin okunmuşsa ses eklenir, yoksa false. */
export const sesimDuyuldu = async (o, msg, duyulan) => sozTutuyor(OKUNACAK, duyulan) >= 0.5 && sesiEkle(o, msg, duyulan);

const boyu = ({ duration: sn, file_size: boy }) =>
  sn < EN_AZ_SN || sn > EN_COK_SN ? `Kayıt ${sn} sn sürdü. Metnin tamamı 10-15 saniyede okunsun, başka söz olmasın.` : boy > EN_BUYUK ? `Dosya çok büyük (en çok ${EN_BUYUK / 1e6} MB). MP3 ya da M4A olarak gönder.` : "";

async function adVer(o, id, metin) {
  const { env, a } = o, x = await oku(env, a.kvGet), s = x.sesler.find((k) => k.id === id);
  const ad = String(metin || "").replace(/\s+/g, " ").trim().slice(0, AD_BOYU).trim();
  if (!s) await listeEkrani(o, x, "⚠️ Bu ses silinmiş.");
  else if (!ad) await sesEkrani(o, x, s, "⚠️ Adı yazıyla gönder.");
  else {
    s.ad = ad;
    await yaz(env, x);
    await sesEkrani(o, x, s, "✅ Adı değişti.");
  }
  return true;
}

async function sesiEkle(o, msg, duyulan) {
  const { env, a } = o, [tur, ses] = kaydi(msg);
  const uygunsuz = boyu(ses), tutma = sozTutuyor(OKUNACAK, duyulan);
  if (uygunsuz) return olmadi(o, uygunsuz);
  // İzin cümlesi okunmadan ses alınmaz: metnin gerisi tutsa da.
  if (tutma < TUTMA || !kelimeler(duyulan).join(" ").includes("izin veriyorum")) return olmadi(o, `Okunan söz metne uymadı, kaydetmedim. Duyduğum: "${e(duyulan.slice(0, 200))}"`);
  const x = await oku(env, a.kvGet);
  if (x.sesler.length >= EN_COK_SES) return listeEkrani(o, x, `⚠️ En çok ${EN_COK_SES} ses saklanır. Yenisi için önce birini sil.`).then(() => true);
  const yol = (await a.tgCall(env.TELEGRAM_BOT_TOKEN, "getFile", { file_id: ses.file_id }))?.result?.file_path;
  // Hata yutulur: adresinde botun anahtarı var, hata defterine düşmesin.
  const r = yol && (await fetch(`https://api.telegram.org/file/bot${env.TELEGRAM_BOT_TOKEN}/${yol}`, { signal: AbortSignal.timeout(15000) }).catch(() => null));
  if (!r?.ok) return olmadi(o, "Kayıt Telegram'dan indirilemedi.");
  const ts = Date.now(), adlar = x.sesler.map((k) => k.ad);
  const yeni = {
    id: ts.toString(36),
    ad: ["Kendi Sesim", ...Array.from({ length: EN_COK_SES }, (_, i) => `${i + 2}. Ses`)].find((ad) => !adlar.includes(ad)),
    // Bir kelimeyi farklı söylediyse motora gerçekten söylediği verilir: kayıtla söz ayrılırsa ilk cümle bozuk çıkar.
    soz: tutma === 1 ? OKUNACAK : duyulan.replace(/\s+/g, " ").trim().slice(0, 400),
    sn: ses.duration || 0,
    ts,
    dosya: [tur, ses.file_id],
  };
  x.sesler.push(yeni);
  await env.CHAT_MEMORY.put(kayitAdi(yeni.id), await r.arrayBuffer());
  await yaz(env, x);
  await sesEkrani(o, x, yeni, "✅ Ses eklendi. Videoları bu ses anlatsın istersen aşağıdan aç, nasıl çıktığını ilk videoda duyarsın.");
  return true;
}

/** Podun istediği ham kayıt. Tek ses saklanan günlerden kalan işlerde kimlik yazmaz. */
export async function sesimKaydi(env, id) {
  const x = await env.CHAT_MEMORY.get(kayitAdi(id || ILK), "arrayBuffer");
  return x ? new Response(x, { headers: { "Content-Type": "application/octet-stream" } }) : new Response("kayıt yok", { status: 404 });
}
