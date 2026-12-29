/**
 * Yedek (/yedek): ayarlar, kuyruk, üretim geçmişi, diziler ve öğrenilenler tek dosya olarak Mert'in sohbetine gelir; haftada bir kendiliğinden.
 *
 * Dosyada şifre, anahtar ve hesap bağlantısı yoktur (yalnız aşağıdaki üç tablo girer) ve dosya botun kendi imzasını taşır: elle
 * değiştirilmiş ya da başka yerden gelen dosya geri yüklenmez. Geri yükleme dosyayı sohbete göndermekle başlar; ne değişeceği gösterilir,
 * düğmeye basılınca önce o anki hâl de yedeklenir. Otopilot yedekten hep kapalı döner.
 */
import { MODLAR } from "./menu.js";
import { OZELLIKLER } from "./ozellik_liste.js";
import { ANA, ciz, dugme, gun, ist, say, tarih } from "./panel.js";

const TUR = "mert-engine-yedek";
const ADI = /^mert_yedek[\w.() -]*\.json$/i;
const EN_BUYUK = 5000000;
const SENARYO_SAYISI = 30; // geçmişteki son videoların tam senaryosu (is_yedek): "yeniden üret" çalışsın
const BEKLEME_SN = 3600;

/** Yedekteki ayar bugünkünün yerine geçer. Yayın modu ayrıca, ne olacağı açıkça yazılarak döner (farki). */
const MOD = "yt_upload_mode";
const AYARLAR = {
  "Takvim saatleri": ["yayin_takvim"],
  "Kalite Kapısı": ["kalite_kapisi"],
  "Video ayarları": ["wiz_yayin", "wiz_sure", "wiz_res", "wiz_kurgu", "wiz_acilis", "wiz_konusma", "wiz_anlatici", "wiz_tts", "wiz_altyazi", "wiz_cins", "wiz_muzik", "wiz_imza", "wiz_abone", "okunus", "muzigim"],
  "Bildirim, kapanma ve otopilot ayarları": ["panel_ayar", "pod_bosta_sn", "otopilot", "karne_kapali", "karne_ogrenme", "fikir_kapali", "gun_kapali", "plan_kapali", "yorum_kapali", "yorum_soz_kapali", "ceviri_kapali", "liste_kapali"],
};
/** Bot bunları her gün yeniler, bugünkü hep daha yenidir: yalnız burada hiç yoksa yedekten gelir. */
const BIRIKENLER = {
  "Botun öğrendikleri": ["inceleme", "koc", "ilham", "kanal_dersi", "karne_ret", "karne_geri", "son_tarzlar", "listeler", "baslik_deneme", "acilis_deneme", "soz_gecmisi", "konu_gecmisi", "konu_dizini", "hazir_verilen"],
  "Kanal ve harcama ölçümleri": ["kanal_gunluk", "video_olcum", "pod_harcama", "hedef"],
  "Botun kendi özelliklerinin kayıtları": ["ozellik_durum", ...Object.keys(OZELLIKLER).map((ad) => `ozellik_${ad}`)],
};
/** Bugünküler kalır, yedekte olup burada olmayanlar eklenir. Vakti geçmiş yayın eklenmez: zamanlayıcı onu hemen herkese açardı. */
const LISTELER = { yayin_plani: ["Yayın sırası", 200], uret_kuyruk: ["Kuyruk", 30], uretim_gecmis: ["Üretim geçmişi", 200], diziler: ["Diziler", 30], fikirler: ["Fikir defteri", 50], secimler: ["Etkileşimli diziler", 30], kahramanlar: ["Fotoğraftan kahramanlar", 20], urunler: ["Ürünler", 20], takimlar: ["Ayar takımları", 8] };

const coz = (x) => { try { return JSON.parse(x); } catch { return null; } };
const liste = (x) => (Array.isArray(x) ? x : []);

async function imzala(env, metin) {
  const enc = new TextEncoder();
  const k = await crypto.subtle.importKey("raw", enc.encode(env.TELEGRAM_BOT_TOKEN), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return [...new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(`mert-yedek:${metin}`)))].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/** { icerik: dosyanın metni, veri: kayıt adı → KV'deki metin }. */
export async function yedekYap(o, simdi = Date.now()) {
  const kv = o.env.CHAT_MEMORY, veri = {};
  const al = async (k) => { const x = await kv.get(k); if (x !== null && x !== undefined) veri[k] = x; };
  await Promise.all([MOD, ...Object.values({ ...AYARLAR, ...BIRIKENLER }).flat(), ...Object.keys(LISTELER)].map(al));
  await Promise.all(liste(coz(veri.uretim_gecmis)).slice(0, SENARYO_SAYISI).map((x) => al(`is_yedek:${x.id}`)));
  const govde = JSON.stringify(veri);
  return { veri, icerik: JSON.stringify({ tur: TUR, surum: 1, ts: simdi, imza: await imzala(o.env, `${simdi}:${govde}`), veri: govde }) };
}

async function gonder(o, not) {
  const { icerik, veri } = await yedekYap(o);
  const form = new FormData();
  form.append("chat_id", String(o.chatId));
  form.append("document", new Blob([icerik], { type: "application/json" }), `mert_yedek_${gun(Date.now())}.json`);
  form.append("disable_notification", "true");
  form.append("caption", `💾 ${not}\n${say(liste(coz(veri.uretim_gecmis)).length)} video kaydı, ${say(liste(coz(veri.uret_kuyruk)).length)} kuyruk işi, ${say(liste(coz(veri.diziler)).length)} dizi ve bütün ayarlar.\nGeri yüklemek için bu dosyayı bana gönder ya da ilet. İçinde şifre yok.`);
  const r = await fetch(`https://api.telegram.org/bot${o.env.TELEGRAM_BOT_TOKEN}/sendDocument`, { method: "POST", body: form, signal: AbortSignal.timeout(20000) }).then((x) => x.json());
  if (!r?.ok) throw new Error(`yedek dosyası gönderilemedi: ${String(r?.description || "yanıt yok").slice(0, 120)}`);
}

/** Sohbete gelen yedek dosyası, onu soran komuta çevrilir; başka belge boş döner. */
export const yedekDosyasi = (msg) => (msg?.document && ADI.test(msg.document.file_name || "") && msg.document.file_size < EN_BUYUK ? `/yedek dosya ${msg.document.file_id}` : "");

/** Dosyayı indirip doğrular: { ts, veri } ya da { hata }. */
async function indir(o, dosya) {
  const { env, a } = o;
  const yol = (await a.tgCall(env.TELEGRAM_BOT_TOKEN, "getFile", { file_id: dosya }))?.result?.file_path;
  const r = yol && (await fetch(`https://api.telegram.org/file/bot${env.TELEGRAM_BOT_TOKEN}/${yol}`, { signal: AbortSignal.timeout(15000) }));
  if (!r?.ok) return { hata: "Dosya Telegram'dan indirilemedi, birazdan yeniden gönder." };
  const x = coz(await r.text());
  if (x?.tur !== TUR || typeof x.veri !== "string") return { hata: "Bu dosya bir yedek değil." };
  if (x.imza !== (await imzala(env, `${x.ts}:${x.veri}`))) return { hata: "Bu dosya bu botun yedeği değil ya da içi değiştirilmiş, yüklemedim." };
  return { ts: Number(x.ts), veri: JSON.parse(x.veri) };
}

/** Geri yüklenince ne değişecek: { yazilacak: {kayıt: metin}, satirlar }. */
async function farki(o, veri) {
  const kv = o.env.CHAT_MEMORY, yazilacak = {}, satirlar = [];
  const biten = new Set([...liste(coz(await kv.get("uret_biten"))), ...[await kv.get("uretim_gecmis"), veri.uretim_gecmis].flatMap((x) => liste(coz(x)).map((k) => k.id))].map(String));
  for (const [k, [ad, sinir]] of Object.entries(LISTELER)) {
    const kimlik = (x) => String(x?.id || x?.videoId || "");
    const eldeki = liste(coz(await kv.get(k))), idler = new Set(eldeki.map(kimlik));
    const eksik = liste(coz(veri[k])).filter((x) => kimlik(x) && !idler.has(kimlik(x)) && !(k === "uret_kuyruk" && biten.has(kimlik(x))) && !(k === "yayin_plani" && !(x.ts > Date.now())));
    const yeni = k === "uretim_gecmis" ? [...eldeki, ...eksik].sort((x, y) => (y.ts || 0) - (x.ts || 0)).slice(0, sinir) : [...eldeki, ...eksik.slice(0, Math.max(0, sinir - eldeki.length))];
    if (yeni.length === eldeki.length) continue;
    yazilacak[k] = JSON.stringify(yeni);
    satirlar.push(
      k === "yayin_plani"
        ? `➕ ${ad}: ${yeni.length - eldeki.length} video eklenir ve <b>herkese açılır</b>: ${yeni.slice(eldeki.length).slice(0, 6).map((x) => tarih(x.ts)).join(", ")}${yeni.length - eldeki.length > 6 ? " ..." : ""}`
        : `➕ ${ad}: ${yeni.length - eldeki.length} kayıt eklenir (şimdi ${eldeki.length})`
    );
  }
  const mod = await o.a.yayinModu(o.env);
  if (MODLAR[veri[MOD]] && veri[MOD] !== mod) {
    yazilacak[MOD] = veri[MOD];
    satirlar.push(`📺 Yayın modu, biten video: ${MODLAR[mod]} → <b>${MODLAR[veri[MOD]]}</b>`);
  }
  for (const [ad, kayitlar] of Object.entries(AYARLAR)) {
    let n = 0;
    for (const k of kayitlar) {
      if (typeof veri[k] !== "string") continue;
      const yeni = k === "otopilot" ? JSON.stringify({ ...coz(veri[k]), acik: false }) : veri[k]; // pod açma izni dosyadan gelmez
      if (yeni === (await kv.get(k))) continue;
      yazilacak[k] = yeni;
      n++;
    }
    if (n) satirlar.push(`🔁 ${ad}: yedekteki hâline döner`);
  }
  for (const [ad, kayitlar] of Object.entries(BIRIKENLER)) {
    const eksik = [];
    for (const k of kayitlar) if (typeof veri[k] === "string" && (await kv.get(k)) === null) eksik.push(k);
    for (const k of eksik) yazilacak[k] = veri[k];
    if (eksik.length) satirlar.push(`➕ ${ad}: burada olmayanlar geri gelir`);
  }
  let senaryo = 0;
  for (const k of Object.keys(veri).filter((x) => /^is_yedek:[\w-]{1,40}$/.test(x)).slice(0, SENARYO_SAYISI)) {
    if (typeof veri[k] !== "string" || (await kv.get(k)) !== null) continue;
    yazilacak[k] = veri[k];
    senaryo++;
  }
  if (senaryo) satirlar.push(`➕ Eski videoların senaryosu: ${senaryo}`);
  return { yazilacak, satirlar };
}

const ayari = async (o) => ({ oto: true, ts: 0, ...(await o.a.kvGet(o.env, "yedek", null, "json")) });
const ayarYaz = (o, x) => o.env.CHAT_MEMORY.put("yedek", JSON.stringify(x));

async function yedekEkrani(o, ayar, not = "") {
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "💾 <b>YEDEK</b>",
      "Ayarların, kuyruğun, üretim geçmişin, dizilerin ve botun öğrendikleri tek dosya olarak bu sohbete gelir. İçinde şifre ve hesap bağlantısı yoktur.",
      "",
      `🕘 Son yedek: <b>${ayar.ts ? tarih(ayar.ts) : "henüz yok"}</b>`,
      `🔁 Her pazar kendiliğinden: <b>${ayar.oto ? "açık" : "kapalı"}</b>`,
      "",
      "♻️ Geri yüklemek için yedek dosyasını bana gönder ya da ilet. Önce ne değişeceğini gösteririm.",
    ],
    [[dugme("💾 Şimdi Yedekle", "/yedek al", "success")], [dugme(ayar.oto ? "🟢 Her pazar yedekle" : "⚪ Her pazar yedekle", "/yedek oto")], [dugme("⬅ Bildirimler", "/bildirimler"), ANA]]
  );
}

/** Yedek komutuysa çalıştırıp true döner. */
export async function yedekKomutu(cmd, parts, o) {
  if (cmd !== "/yedek") return false;
  const [, is = "", deger = ""] = parts, kv = o.env.CHAT_MEMORY;
  const ayar = await ayari(o);
  if (is === "al") {
    const yeni = { ...ayar, ts: Date.now() };
    await gonder(o, "Yedeğin hazır.");
    await ayarYaz(o, yeni);
    await yedekEkrani(o, yeni, "✅ Yedek dosyası bu sohbete gönderildi.");
  } else if (is === "oto") {
    const yeni = { ...ayar, oto: !ayar.oto };
    await ayarYaz(o, yeni);
    await yedekEkrani(o, yeni, yeni.oto ? "✅ Her pazar yedek dosyası gelecek." : "✅ Haftalık yedek kapandı.");
  } else if (is === "dosya" && deger) {
    const { hata, ts, veri } = await indir(o, deger);
    const { satirlar = [] } = hata ? {} : await farki(o, veri);
    if (hata || !satirlar.length) await ciz({ ...o, messageId: null }, [hata ? `⚠️ ${hata}` : `✅ Bu yedekteki (${tarih(ts)}) her şey zaten burada, yapılacak bir şey yok.`], [[dugme("💾 Yedek", "/yedek"), ANA]]);
    else {
      await kv.put("yedek_bekleyen", JSON.stringify({ dosya: deger }), { expirationTtl: BEKLEME_SN });
      await ciz({ ...o, messageId: null }, [`♻️ <b>${tarih(ts)} YEDEĞİ</b>`, "Geri yüklersem:", "", ...satirlar, "", "Şimdiki kuyruğun, videoların ve dizilerin silinmez. Otopilot kapalı gelir. Yüklemeden önce bugünkü hâlin de dosya olarak gelir."], [[dugme("♻️ Geri Yükle", "/yedek geri", "success"), dugme("Vazgeç", "/yedek vazgec")]]);
    }
  } else if (is === "geri") {
    const { dosya } = (await o.a.kvGet(o.env, "yedek_bekleyen", null, "json")) || {};
    if (!dosya) return ciz(o, ["Bu isteğin süresi doldu. Yedek dosyasını yeniden gönder."], [[dugme("💾 Yedek", "/yedek"), ANA]]).then(() => true);
    const { hata, ts, veri } = await indir(o, dosya);
    if (hata) return ciz(o, [`⚠️ ${hata}`], [[dugme("💾 Yedek", "/yedek"), ANA]]).then(() => true);
    await gonder(o, "Geri yüklemeden önceki hâlin. Pişman olursan bu dosyayı gönder.");
    const { yazilacak, satirlar } = await farki(o, veri);
    for (const [k, x] of Object.entries(yazilacak)) await kv.put(k, x);
    await kv.delete("yedek_bekleyen"); // en sonda: yarıda kesilen geri yükleme yazarda baştan yapılabilsin
    await ciz(o, [`✅ <b>${tarih(ts)} yedeği geri yüklendi</b>`, "", ...satirlar], [[dugme("📋 Kuyruk", "/kuyruk"), dugme("⚙️ Ayarlar", "/ayarlar")], [ANA]]);
  } else if (is === "vazgec") {
    await kv.delete("yedek_bekleyen");
    await yedekEkrani(o, ayar, "Hiçbir şey değişmedi.");
  } else await yedekEkrani(o, ayar);
  return true;
}

/** Zamanlayıcıdan 15 dakikada bir çağrılır: pazar 20:00'den sonra haftada bir dosya. İşlemci isteyen kısmı yazar yapar. */
export async function yedekZamanlayici(o) {
  const t = ist();
  if (t.getUTCDay() !== 0 || t.getUTCHours() < 20) return;
  const ayar = await ayari(o);
  if (!ayar.oto || Date.now() - ayar.ts < 2 * 86400000) return;
  if (!(await o.a.yazaraVer(o.env, "yedek", { yedek: true }))) await haftalikYedek(o);
}

/** Tarih ancak dosya gidince yazılır: kesilen ya da düşen gönderim aynı akşam 15 dakika sonra yeniden denenir. */
export async function haftalikYedek(o) {
  await gonder(o, "Haftalık yedeğin.");
  await ayarYaz(o, { ...(await ayari(o)), ts: Date.now() });
}
