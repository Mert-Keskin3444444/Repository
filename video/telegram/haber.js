/**
 * Biten videonun haberi. Mert'e giden bildirim kaybolmaz: Telegram o an almazsa saklanır, 15 dakikalık tur yeniden yollar.
 *
 * Ekibe de aynı dakikada tek satır gider: bot deposuna haber yollar, .github/workflows/video_haberi.yml (main dalında) onu "Video haberleri"
 * PR'ının altına yazar, PR'ı izleyen ekip uyanır. 31 Aralık 2026'da yayınlanan denemeyi ekipten önce Mert görmüştü. Depo herkese açıktır: konu,
 * başlık, video adresi, tutar ve kimlik yazılmaz; hata metni de yazılmaz, yalnız tanınan nedenin adı yazılır. Ekip olmasa da bot aynı çalışır.
 */
import { kusurSozleri } from "./kalite_kapisi.js";
import { ist } from "./panel.js";

const KALAN = "haber_kalan"; // gidemeyenler: [{ mesaj ya da satir, n: kaç kez denendi }]
const EN_COK = 10, DENEME = 4;

/** Yinelemekle düzelir mi? 4xx'te isteğin kendisi reddedilmiştir; yalnız 429 (çok istek) geçicidir. */
const gecici = (kod) => !(kod >= 200 && kod < 500) || kod === 429;

async function mesajYolla({ env, a }, mesaj) {
  const r = await a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", mesaj).catch(() => null);
  return !r?.ok && gecici(r?.error_code);
}
async function satirYolla({ env, a }, satir) {
  if (!env.GITHUB_TOKEN) return false;
  const r = await fetch(`https://api.github.com/repos/${a.GITHUB_REPO}/dispatches`, {
    method: "POST", signal: AbortSignal.timeout(5000), body: JSON.stringify({ event_type: "video-haberi", client_payload: { satir } }),
    headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "MertEngineBot" },
  }).catch(() => null);
  return gecici(r?.status);
}
/** Dönen: gidemedi, sonra yinelenmeli. */
const haberDene = (o, { mesaj, satir }) => (mesaj ? mesajYolla(o, mesaj) : satirYolla(o, satir));

async function haberiYolla(o, x) {
  if (!(await haberDene(o, x))) return;
  const kv = o.env.CHAT_MEMORY;
  await kv.put(KALAN, JSON.stringify([...((await kv.get(KALAN, { type: "json" })) || []), { ...x, n: 1 }].slice(-EN_COK)), { expirationTtl: 86400 });
}
/** Videonun sonucunu Mert'e yazar. İş kuyruktan düştüğü için pod bu mesajı bir daha yollamaz. */
export const sonucuSoyle = (o, mesaj) => haberiYolla(o, { mesaj });
/** Ekibe tek satır. GitHub anahtarı yoksa ya da geçersizse hiçbir şey yapmaz. */
export const ekibeSoyle = (o, satir) => haberiYolla(o, { satir });

/** 15 dakikalık tur: gidemeyenler yeniden yollanır, dördüncü denemede de gitmeyen bırakılır. KV'nin günlük yazma hakkı azdır: turda tek yazış. */
export async function kalanHaberler(o) {
  const kv = o.env.CHAT_MEMORY, kalan = await kv?.get(KALAN, { type: "json" });
  if (!kalan?.length) return;
  const yine = [];
  for (const x of kalan) if ((await haberDene(o, x)) && x.n + 1 < DENEME) yine.push({ ...x, n: x.n + 1 });
  await (yine.length ? kv.put(KALAN, JSON.stringify(yine), { expirationTtl: 86400 }) : kv.delete(KALAN));
}

const NEDENLER = [
  [/invalid_grant|YouTube oturumu|OAuth/i, "YouTube oturumu düşmüş"], [/uploadLimit|quota|exceeded the number/i, "YouTube'un günlük hakkı dolmuş"], [/out of memory|OutOfMemory/i, "kart belleği yetmedi"],
  [/süre sınırı|TimeoutExpired/, "süre sınırı aşıldı"], [/No space left|ENOSPC/i, "disk dolu"], [/fps/, "60 fps çıkmadı"], [/biçim yanlış/, "yanlış biçimde çıktı"], [/ses eklenemedi/, "ses eklenemedi"],
  [/dosya bulunamadı/, "video dosyası yok"], [/pod yarıda kapandı/, "pod yarıda kapandı"], [/HTTP 5\d\d|URLError|Connection|timed out/, "bağlantı koptu"],
];
const UYARI = /^⚠️ (kapak üretilemedi|kapak yüklenemedi|ilk yorum atılamadı|altyazı düğmesi|bölüm atlandı|Pod yüklemenin hemen ardından kapanmış|Kod güncellenemedi)/gm;

/** Bitiş bildiriminden ekibin satırı. Yazı podun mesajıdır (otonom_daemon.py _yayinla_ve_bitir). */
export function haberSatiri(is, body, an = Date.now()) {
  const yazi = String(body.message || "");
  const sonuc = body.kapi ? "kusurlu çıktı, gizli, Mert'in kararını bekliyor" : body.yayin ? "hazır, gizli yüklendi" : body.tekrar ? "üretildi ama YouTube'a yüklenemedi" : /shorts\/|youtu\.be\//.test(yazi) ? "yayında" : "üretilemedi";
  const olmadi = body.tekrar || sonuc === "üretilemedi";
  const kusurlar = kusurSozleri(body.kusur), uyarilar = [...yazi.matchAll(UYARI)].map(([, u]) => u);
  return [
    `${olmadi ? "❌" : "🎬"} ${is?.deneme ? "Deneme videosu" : is?.yeniden ? "Düzeltilen video" : "Video"} ${sonuc}`,
    ist(an).toISOString().slice(11, 16),
    olmadi && `neden: ${NEDENLER.find(([d]) => d.test(yazi))?.[1] || "tanınmadı, notlarına bakılsın"}`,
    yazi.match(/\d+ dk sürdü/)?.[0],
    !olmadi && (kusurlar.length ? `kusur: ${kusurlar.join("; ")}` : "kesin kusur yok"),
    uyarilar.length && `uyarı: ${uyarilar.join("; ")}`,
  ].filter(Boolean).join(" • ");
}
export const videoHaberi = (o, is, body) => ekibeSoyle(o, haberSatiri(is, body));
