/**
 * Dış nöbetçi: Telegram botu kapanırsa onu uyandıran ve Mert'e haber veren ayrı, küçük worker. Botun kendi nöbetçisi
 * (video/telegram/nobetci.js) bağlantılara bakar ama botla birlikte susar.
 *
 * Beş dakikada bir /saglik'i açar. Bot açılmıyorsa ilk bakışta GitHub'daki uyandırıcıyı çağırır (tools/onarim/uyandir.mjs: önceki sürüme döner,
 * silinmişse yeniden kurar), dakikada bir bakmayı sürdürür, üçüncü bakışta hâlâ kapalıysa Mert'e yazar, uyanınca onu da söyler. Bot açık ama zamanlayıcısı durmuşsa turları
 * buradan yaptırır, zamanlayıcıyı uyandırıcıya kurdurur. Burada sürüm değiştirilmez, pod açılmaz; nöbetçinin internetten adresi yoktur.
 */
const DEPO = "Mert-Keskin3444444/Repository";
const DK = 60000;
const SINIR = 3; // tek aksama haber edilmez
const NOBET_ESKI_MS = 100 * DK; // botun nöbeti saatte bir tazelenir, turu çeyrek saatte birdir
const VEKIL_MS = 24 * 60 * DK; // duran zamanlayıcının turları bu kadar süre buradan yaptırılır, sonra kendi kendine dönmüş mü diye bakılır
const TUR_MS = 14 * DK;
const ZOR_MS = 30 * DK; // uyandırma genelde beş dakika sürer; bundan uzunsa Mert'in eli gerekir
const TEKRAR_MS = 24 * 60 * DK;
const BEKLE_MS = 20000;

const CLOUDFLARE = { text: "↩️ Önceki sürüme dön (Cloudflare)", url: "https://dash.cloudflare.com/?to=/:account/workers/services/view/mert-engine-telegram/production/deployments" };
const GITHUB = { text: "▶️ Uyandırıcıyı elle başlat (GitHub)", url: `https://github.com/${DEPO}/actions/workflows/bot_uyandir.yml` };
const RUNPOD = { text: "🖥 Açık pod var mı? (RunPod)", url: "https://console.runpod.io/pods" };
const KAPANDI = (hata, cagrildi) =>
  `🚨 BOT KAPANDI (${hata})\nDış nöbetçiyim. ${cagrildi ? "Botu şimdi uyandırıyorum, genelde beş dakika sürer. Senin bir şey yapman gerekmiyor." : "Uyandırıcıyı başlatamadım: GitHub yanıt vermiyor ya da anahtarı geçersiz. Denemeyi sürdürüyorum, istersen aşağıdan elle başlat."}\n\nYazdıkların kaybolmaz, bot açılınca sırayla işlenir. Uyanınca buraya yazarım.`;
const UYANMADI = (hata, dk) =>
  `🚨 BOTU UYANDIRAMADIM (${hata})\nDış nöbetçiyim. Bot ${dk} dakikadır kapalı, denemeyi sürdürüyorum.\n\nElle açmak için Cloudflare'i aç, bir önceki sürümün yanındaki üç noktadan Rollback'e bas. Üretim sürüyorduysa RunPod'da açık pod kalmasın.`;
const DURDU =
  "⏱ BOTUN ZAMANLAYICISI DURDU\nDış nöbetçiyim. Bot düğmelere yanıt veriyor ama saatlik işlerini iki saattir bitiremiyor: planlı yayın, hatırlatma ve boşta kalan podu kapatma aksayabilir.\n\nZamanlayıcıyı yeniden kurduruyorum, turları da ben yaptırmayı deniyorum. Cloudflare'in günlük hakkı dolduysa 03:00'te kendiliğinden yenilenir. Düzelince buraya yazarım.";
const UYANDI = (dk) => `✅ BOT UYANDI\n${dk} dakika kapalı kaldı. Bu arada yazdıkların şimdi işleniyor.`;

function sureli(soz) {
  let sayac;
  return Promise.race([soz, new Promise((_, red) => (sayac = setTimeout(() => red(new Error("zaman aşımı")), BEKLE_MS)))]).finally(() => clearTimeout(sayac));
}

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

/** neden: "hata" (bot açılmıyor) ya da "zaman" (zamanlayıcısı durmuş). */
const uyandir = async (kimlik, neden) => {
  if (!kimlik?.github) return false;
  const r = await fetch(`https://api.github.com/repos/${DEPO}/dispatches`, {
    method: "POST", signal: AbortSignal.timeout(BEKLE_MS), body: JSON.stringify({ event_type: "bot-uyandir", client_payload: { neden } }),
    headers: { Authorization: `Bearer ${kimlik.github}`, Accept: "application/vnd.github+json", "User-Agent": "MertEngineBot" },
  }).catch(() => null);
  return Boolean(r?.ok);
};

/**
 * Kayıt: { kimlik, cesit: "hata" (bot açılmıyor) ya da "zaman" (turları yapılmıyor), bas: kusurun ilk görüldüğü an, bos: arka arkaya kaç bakıştır
 * sürüyor, cagri: uyandırıcının son çağrıldığı an, haber: o kusur için son haberin anı, zor: son "uyandıramadım" haberinin anı,
 * vekil: turların buradan yaptırılacağı son an, tur: yaptırılan son tur }.
 */
export class Nabiz {
  constructor(durum, env) {
    this.kayit = durum.storage;
    this.env = env;
    this.sira = Promise.resolve();
  }

  async fetch() {
    await this.bakis();
    return new Response("");
  }

  /** Kusur görülünce kurulan bir dakikalık bakış. */
  alarm() {
    return this.bakis();
  }

  /** Beş dakikalık bakışla bir dakikalık bakış üst üste binerse sıraya girer: kayıt iki kez sayılmaz. */
  bakis() {
    return (this.sira = this.sira.catch(() => {}).then(() => this.bak()));
  }

  async bak() {
    const { env } = this, simdi = Date.now();
    const d = (await this.kayit.get("nabiz")) || {};
    // Bot sağlamken alınıp saklanır: çöktüğünde ondan istenemez.
    d.kimlik = (await sureli(env.DIS_NOBET.kimlik()).catch(() => null)) || d.kimlik;
    const kusur = await botaBak(env, simdi);
    const cesit = kusur?.hata ? "hata" : kusur ? "zaman" : "";
    if (cesit !== (d.cesit || "")) {
      // Düzeldiği söylenemezse kayıt değişmez, sonraki bakışta yeniden denenir. Bu arada büsbütün çöktüyse onun kendi haberi gelir.
      if (d.haber && cesit !== "hata" && !(await yaz(d.kimlik, d.cesit === "hata" ? UYANDI(Math.max(1, Math.round((simdi - d.bas) / DK))) : "✅ Botun zamanlayıcısı yeniden çalışıyor."))) return;
      Object.assign(d, { cesit, bas: simdi, bos: 0, cagri: 0, haber: 0, zor: 0 });
    }
    if (cesit) {
      d.bos++;
      // İlk bir saat on dakikada bir, sonra saatte bir. Yanlış alarm zarar vermez: uyandırıcı önce kendisi bakar.
      if (simdi - d.cagri >= (simdi - d.bas < 60 * DK ? 10 : 60) * DK && (await uyandir(d.kimlik, cesit))) d.cagri = simdi;
      if (d.bos >= SINIR) {
        if (kusur.zaman) d.haber = simdi - d.haber > TEKRAR_MS && (await yaz(d.kimlik, DURDU, [RUNPOD])) ? simdi : d.haber;
        else if (!d.haber) d.haber = (await yaz(d.kimlik, KAPANDI(kusur.hata, d.cagri), d.cagri ? [RUNPOD] : [GITHUB, RUNPOD])) ? simdi : 0;
        else if (simdi - d.bas >= ZOR_MS && simdi - d.zor > TEKRAR_MS && (await yaz(d.kimlik, UYANMADI(kusur.hata, Math.round((simdi - d.bas) / DK)), [CLOUDFLARE, GITHUB, RUNPOD]))) d.zor = simdi;
      }
      if (d.bos < SINIR || (kusur.hata && simdi - d.bas < ZOR_MS)) await this.kayit.setAlarm(simdi + DK);
    }
    if (kusur?.zaman) d.vekil = simdi + VEKIL_MS;
    if (d.vekil > simdi && !kusur?.hata && simdi - (d.tur || 0) >= TUR_MS) {
      d.tur = simdi;
      await sureli(env.DIS_NOBET.tur()).catch(() => {});
    }
    await this.kayit.put("nabiz", d);
  }
}

export default {
  fetch: () => new Response("", { status: 404 }),
  scheduled: (_olay, env) => env.NABIZ.get(env.NABIZ.idFromName("tek")).fetch("https://nabiz/"),
};
