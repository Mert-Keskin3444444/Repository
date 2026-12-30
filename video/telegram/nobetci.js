/**
 * Nöbetçi: bot kendi bağlantılarını saatte bir dener. Biri koparsa Mert'e bir kez, ne yapacağını ve düğmesini yazar; düzelince de söyler.
 * Pod açmaz, hiçbir şeyi kendisi değiştirmez. RunPod'da yalnız anahtarın yetkisine bakar; ulaşılamadığını zamanlayıcının kendisi (runpodErisimi) söyler.
 */
import { anahtarliEnv, kaliciNotu, kaliciTuslari, ytOturum } from "./anahtar.js";
import { ciz, dugme, e, ortalama, para } from "./panel.js";
import { GROQ, modelDurumu } from "./model.js";
import { v2Yetkisi } from "./runpod.js";
import { sirYedekle } from "./sir_yedegi.js";

const ARALIK_MS = 55 * 60000;
const GUN_MS = 86400000;
const YAKIN_GUN = 2;
const PANEL = [dugme("🩺 Sistem", "+/sistem"), dugme("⚡ Panel", "+/panel")];
const BAGLA = [dugme("🔑 YouTube'u Bağla", "+/youtube_bagla", "primary")];

/** "acik", "kapali", "bitiyor" ya da ağ hatasında null: emin olunmayan durum haber verilmez, eskisi kalır. */
async function youtubeDurumu(env) {
  const { token, kapali, biter } = await ytOturum(env);
  if (token) return { durum: biter && biter - Date.now() < YAKIN_GUN * GUN_MS ? "bitiyor" : "acik", biter };
  return { durum: kapali ? "kapali" : null };
}

async function groqDurumu(env) {
  const r = await fetch(`${GROQ}/models`, { signal: AbortSignal.timeout(7000), headers: { Authorization: `Bearer ${env.GROQ_API_KEY}` } }).catch(() => null);
  if (r?.status === 401) return { durum: "kapali", kalkan: [] };
  const liste = r?.ok ? (await r.json().catch(() => null))?.data || [] : [];
  return { durum: liste.length ? "acik" : null, kalkan: liste.length ? await modelDurumu(env, liste) : [] };
}

const HABER = {
  youtube: {
    kapali: () => [["🔑 <b>YOUTUBE OTURUMU KAPANDI</b>", "Google, botun kanalına girişini kapattı. Bağlayana kadar videolar yüklenemez, yayın ve sayılar durur.", "", "Telefondan bir dakikada yeniden bağlarsın. Açılan ekrandaki ilk adımı (Kalıcı Yap) da yaparsan bir daha istemem:"], [BAGLA, PANEL]],
    bitiyor: (biter, env) => [["⏳ <b>YOUTUBE OTURUMU KAPANMAK ÜZERE</b>", `Google iznin süresi ${Math.max(1, Math.round((biter - Date.now()) / 3600000))} saat içinde doluyor. Şimdi yeniden bağlarsan yayın hiç durmaz.`, "", kaliciNotu(biter)], [kaliciTuslari(env, "+/youtube_bagla"), PANEL]],
    // Süreli izin ilk görüldüğünde bir kez: kapanmasını beklemeden kalıcı yapılabilsin.
    sureli: (biter, env) => [["♾ <b>YOUTUBE'U KALICI BAĞLA</b>", "YouTube bağlı ve çalışıyor.", "", kaliciNotu(biter)], [kaliciTuslari(env, "+/youtube_bagla"), PANEL]],
    acik: () => [["✅ YouTube oturumu yeniden açık, yükleme ve yayın çalışıyor."], [PANEL]],
  },
  groq: {
    kapali: () => [["🔑 <b>GROQ ANAHTARI GEÇERSİZ</b>", "Sohbet, sesli mesaj ve konu bulma durdu. Anahtarı ücretsiz yenilersin:"], [[dugme("🔑 Anahtarı Yenile", "+/anahtarlar groq", "primary")], PANEL]],
    acik: () => [["✅ Groq anahtarı yeniden geçerli."], [PANEL]],
  },
  runpod: {
    kapali: () => [["🔑 <b>RUNPOD ANAHTARI YENİLENMELİ</b>", "RunPod, botun kullandığı eski bağlantıyı 2027'nin başında kapatıyor. Anahtarının yeni bağlantıda pod açıp kapatma izni yok: o gün gelince video üretilemez.", "", "Yeni anahtarı bir dakikada alırsın:"], [[dugme("🔑 Anahtarı Yenile", "+/anahtarlar runpod", "primary")], PANEL]],
    acik: () => [["✅ RunPod anahtarı pod açıp kapatabiliyor."], [PANEL]],
  },
};

/** 15 dakikalık zamanlayıcı çağırır; işini saatte bir yapar. */
export async function nobetTut(o) {
  const { env } = o;
  const eski = (await o.a.kvGet(env, "nobetci", null, "json")) || {};
  if (Date.now() - (eski.ts || 0) < ARALIK_MS) return;
  const [youtube, groq, runpod] = await Promise.all([youtubeDurumu(env), groqDurumu(env), v2Yetkisi(env)]);
  const adi = (x) => x.split("/").at(-1);
  const model = groq.durum === "acik" ? groq.kalkan.map((x) => (x.yerine ? `${adi(x.model)} kaldırıldı, yerine ${adi(x.yerine)} yazıyor` : `${adi(x.model)} kaldırıldı, öteki modeller yazıyor`)).join("\n") : eski.model || "";
  const yeni = { ts: Date.now(), youtube: youtube.durum || eski.youtube, groq: groq.durum || eski.groq, runpod: runpod || eski.runpod, model, sureli: youtube.durum === "acik" || youtube.durum === "bitiyor" ? Boolean(youtube.biter) : eski.sureli };
  // Önce kayıt: yazılamazsa aynı haber her 15 dakikada bir gelirdi.
  await env.CHAT_MEMORY.put("nobetci", JSON.stringify(yeni));
  for (const [ad, ek] of [["youtube", youtube.biter], ["groq"], ["runpod"]]) {
    if (yeni[ad] === eski[ad] || (yeni[ad] === "acik" && eski[ad] !== "kapali")) continue;
    await ciz({ ...o, acil: ad === "youtube" && yeni.youtube === "kapali" }, ...HABER[ad][yeni[ad]](ek, env));
  }
  if (yeni.sureli && !eski.sureli && yeni.youtube === "acik") await ciz(o, ...HABER.youtube.sureli(youtube.biter, env));
  if (model && model !== eski.model) await ciz(o, ["🤖 <b>YAPAY ZEKÂ MODELİ DEĞİŞTİ</b>", e(model), "", "<i>Senin yapacağın bir şey yok, senaryolar yazılmayı sürdürüyor.</i>"], [PANEL]);
}

/** Pod açılmadan önce: üretilen video yüklenemeyecekse ya da para yarıda bitecekse nedeni, yoksa null. */
export async function onKontrol(env, bakiye, kuyruk, gecmis) {
  const [is] = kuyruk;
  if (!is) return null;
  const usd = ortalama(gecmis, is)?.usd;
  if (bakiye !== null && usd && bakiye < usd) return `Bakiyen ${para(bakiye)}, sıradaki video yaklaşık ${para(usd)} tutuyor. Para yarıda biterse RunPod podu kapatır, harcanan boşa gider.`;
  const { kapali } = await ytOturum(env);
  return kapali ? "YouTube oturumu kapalı: video üretilir ama kanala yüklenemez. Önce Sistem ekranındaki Anahtarlar'dan YouTube'u bağla." : null;
}

/** Bot çökünce dış nöbetçi (video/nobetci) Mert'e bununla yazar, onarıcıyı bununla çağırır. Yalnız giris.js'teki DisNobet verir. */
export async function disNobetKimligi(ham) {
  const env = await anahtarliEnv(ham, ham);
  // Nöbetçinin yaşadığı /saglik'ten görülsün; günde bir kez yazılır.
  const gun = new Date().toISOString().slice(0, 10);
  if ((await ham.CHAT_MEMORY.get("dis_nobet")) !== gun) await ham.CHAT_MEMORY.put("dis_nobet", gun).catch(() => {});
  await sirYedekle(ham).catch(() => {});
  return { token: env.TELEGRAM_BOT_TOKEN, kime: env.TELEGRAM_USER_ID, github: env.GITHUB_TOKEN || "" };
}
