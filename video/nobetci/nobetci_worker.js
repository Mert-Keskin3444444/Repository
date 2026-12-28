/**
 * Dış nöbetçi: Telegram botu susarsa bunu Mert'e haber veren ayrı, küçük worker. Botun kendi nöbetçisi (video/telegram/nobetci.js) bağlantılara
 * bakar ama botla birlikte susar.
 *
 * Çeyrek saatte bir /saglik'i açar. Arka arkaya üç bakış boşa giderse Mert'e bir kez yazar ve GitHub'daki onarıcıyı çağırır; bozuk sürümü geri
 * almak onarıcının işidir (tools/onarim/onar.mjs canliyiKoru), burada sürüm değiştirilmez. Bot açık ama zamanlayıcısı durmuşsa turu buradan
 * yaptırır. Pod açmaz, internetten adresi yoktur.
 */
const DEPO = "Mert-Keskin3444444/Repository";
const SINIR = 3;
const NOBET_ESKI_MS = 100 * 60000; // botun nöbeti saatte bir tazelenir, turu çeyrek saatte birdir
const VEKIL_MS = 24 * 3600000; // duran zamanlayıcının turları bu kadar süre buradan yaptırılır, sonra kendi kendine dönmüş mü diye bakılır
const TEKRAR_MS = 24 * 3600000;
const BEKLE_MS = 20000;

const CLOUDFLARE = { text: "↩️ Önceki sürüme dön (Cloudflare)", url: "https://dash.cloudflare.com/?to=/:account/workers/services/view/mert-engine-telegram/production/deployments" };
const RUNPOD = { text: "🖥 Açık pod var mı? (RunPod)", url: "https://console.runpod.io/pods" };
const SUSTU = (hata) =>
  `🚨 BOT YANIT VERMİYOR\nDış nöbetçiyim. Arka arkaya üç kez denedim, bot açılmadı (${hata}).\n\nOnarıcıyı çağırdım: son sürüm bozuksa önceki sürüme kendisi döner. Bot düzelince buraya yazarım.\n\nBirkaç saatte düzelmezse Cloudflare'i aç, bir önceki sürümün yanındaki üç noktadan Rollback'e bas. Üretim sürüyorduysa RunPod'da açık pod kalmasın.`;
const DURDU =
  "⏱ BOTUN ZAMANLAYICISI DURDU\nDış nöbetçiyim. Bot düğmelere yanıt veriyor ama saatlik işlerini iki saattir bitiremiyor: planlı yayın, hatırlatma ve boşta kalan podu kapatma aksayabilir.\n\nTurları ben yaptırmayı deniyorum. Cloudflare'in günlük hakkı dolduysa 03:00'te kendiliğinden yenilenir. Düzelince buraya yazarım.";

const sureli = (soz) => Promise.race([soz, new Promise((_, red) => setTimeout(() => red(new Error("zaman aşımı")), BEKLE_MS))]);

/** Botun kusuru: { hata, zaman } ya da sağlamsa null. zaman: bot açık, turları yapılmıyor. */
async function botaBak(env, simdi) {
  try {
    const r = await sureli(env.BOT.fetch("https://bot/saglik"));
    if (!r.ok) return { hata: `HTTP ${r.status}` };
    const s = await r.json();
    if (!s.ok) return { hata: "sağlık yanıtı bozuk" };
    return s.nobet && simdi - Date.parse(s.nobet) > NOBET_ESKI_MS ? { zaman: true } : null;
  } catch (h) {
    return { hata: h?.message === "zaman aşımı" ? "20 saniyede yanıt gelmedi" : "bot açılırken hata veriyor" };
  }
}

async function yaz(kimlik, text, tuslar) {
  if (!kimlik?.token) return false;
  const r = await fetch(`https://api.telegram.org/bot${kimlik.token}/sendMessage`, {
    method: "POST", signal: AbortSignal.timeout(BEKLE_MS), headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: kimlik.kime, text, ...(tuslar && { reply_markup: { inline_keyboard: tuslar.map((t) => [t]) } }) }),
  }).catch(() => null);
  return Boolean(r?.ok);
}

const onariciyiCagir = (kimlik) =>
  kimlik?.github &&
  fetch(`https://api.github.com/repos/${DEPO}/dispatches`, {
    method: "POST", signal: AbortSignal.timeout(BEKLE_MS), body: JSON.stringify({ event_type: "bot-onarim" }),
    headers: { Authorization: `Bearer ${kimlik.github}`, Accept: "application/vnd.github+json", "User-Agent": "MertEngineBot" },
  }).catch(() => null);

/**
 * Kayıt: { kimlik, cesit: "hata" (bot açılmıyor) ya da "zaman" (turları yapılmıyor), bos: aynı kusurla arka arkaya bakış, haber: o kusur için
 * son haberin anı, acikHaber: Mert'e "düzeldi" denmesi gerekiyor, vekil: turların buradan yaptırılacağı son an }.
 */
export class Nabiz {
  constructor(durum, env) {
    this.kayit = durum.storage;
    this.env = env;
  }

  async fetch() {
    const { env } = this, simdi = Date.now();
    const d = (await this.kayit.get("nabiz")) || {};
    // Bot sağlamken alınıp saklanır: çöktüğünde ondan istenemez.
    d.kimlik = (await sureli(env.DIS_NOBET.kimlik()).catch(() => null)) || d.kimlik;
    const kusur = await botaBak(env, simdi);
    if (kusur?.zaman) d.vekil = simdi + VEKIL_MS;
    if (d.vekil > simdi && !kusur?.hata) await sureli(env.DIS_NOBET.tur()).catch(() => {});
    if (!kusur) {
      if (d.acikHaber && (await yaz(d.kimlik, "✅ Bot yeniden çalışıyor."))) d.acikHaber = false;
      Object.assign(d, { cesit: "", bos: 0, haber: 0 });
    } else {
      const cesit = kusur.hata ? "hata" : "zaman";
      if (d.cesit !== cesit) Object.assign(d, { cesit, bos: 0, haber: 0 });
      d.bos++;
      if (kusur.hata && d.bos % 4 === SINIR) await onariciyiCagir(d.kimlik); // üçüncü bakışta, sonra saatte bir
      if (d.bos >= SINIR && simdi - d.haber > TEKRAR_MS && (await yaz(d.kimlik, kusur.hata ? SUSTU(kusur.hata) : DURDU, kusur.hata ? [CLOUDFLARE, RUNPOD] : [RUNPOD]))) Object.assign(d, { haber: simdi, acikHaber: true });
    }
    await this.kayit.put("nabiz", d);
    return new Response("");
  }
}

export default {
  fetch: () => new Response("", { status: 404 }),
  scheduled: (_olay, env) => env.NABIZ.get(env.NABIZ.idFromName("tek")).fetch("https://nabiz/"),
};
