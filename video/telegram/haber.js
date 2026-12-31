/**
 * Biten videonun haberi. Mert'e giden bildirim kaybolmaz: Telegram o an almazsa saklanır, 15 dakikalık tur yeniden yollar.
 *
 * Ekibe de aynı dakikada tek satır gider: bot deposuna haber yollar, .github/workflows/video_haberi.yml (main dalında) onu "Video haberleri"
 * PR'ının altına yazar, PR'ı izleyen ekip uyanır. 31 Aralık 2026'da yayınlanan denemeyi ekipten önce Mert görmüştü. Depo herkese açıktır: konu,
 * başlık, video adresi, tutar ve kimlik yazılmaz; hata metni de yazılmaz, yalnız tanınan nedenin adı yazılır. Ekip olmasa da bot aynı çalışır.
 */
import { kusurSozleri } from "./kalite_kapisi.js";
import { ist } from "./panel.js";

const KALAN = "haber_kalan"; // gidemeyenler: [{ mesaj } ya da { satir }]
const SON = "haber_son"; // ekibe en son yazılan işin kimliği: pod ulaşmayan bildirimi yineler, haber ikilenmesin
const EN_COK = 10;

const kaldi = async (env, x) => env.CHAT_MEMORY.put(KALAN, JSON.stringify([...((await env.CHAT_MEMORY.get(KALAN, { type: "json" })) || []), x].slice(-EN_COK)), { expirationTtl: 86400 });
/** Yinelemekle düzelir mi? 4xx'te mesajın kendisi reddedilmiştir; yalnız 429 (çok istek) geçicidir. */
const gecici = (r) => !r?.ok && !(r?.error_code >= 400 && r.error_code < 500 && r.error_code !== 429);

/** Videonun sonucunu Mert'e yazar. İş kuyruktan düştüğü için pod bu mesajı bir daha yollamaz. */
export async function sonucuSoyle({ env, a }, mesaj) {
  if (gecici(await a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", mesaj).catch(() => null))) await kaldi(env, { mesaj });
}

async function depoya(o, satir) {
  const r = await fetch(`https://api.github.com/repos/${o.a.GITHUB_REPO}/dispatches`, {
    method: "POST", signal: AbortSignal.timeout(9000), body: JSON.stringify({ event_type: "video-haberi", client_payload: { satir } }),
    headers: { Authorization: `Bearer ${o.env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "MertEngineBot" },
  }).catch(() => null);
  return Boolean(r?.ok);
}
/** Ekibe tek satır. GitHub anahtarı yoksa hiçbir şey yapmaz. */
export async function ekibeSoyle(o, satir) {
  if (o.env.GITHUB_TOKEN && !(await depoya(o, satir))) await kaldi(o.env, { satir });
}

const NEDENLER = [
  [/invalid_grant|YouTube oturumu|OAuth/i, "YouTube oturumu düşmüş"], [/uploadLimit|quota|exceeded the number/i, "YouTube'un günlük hakkı dolmuş"], [/out of memory|OutOfMemory/i, "kart belleği yetmedi"],
  [/süre sınırı|TimeoutExpired/, "süre sınırı aşıldı"], [/No space left|ENOSPC/i, "disk dolu"], [/fps/, "60 fps çıkmadı"], [/biçim yanlış/, "yanlış biçimde çıktı"], [/ses eklenemedi/, "ses eklenemedi"],
  [/dosya bulunamadı/, "video dosyası yok"], [/pod yarıda kapandı/, "pod yarıda kapandı"], [/HTTP 5\d\d|URLError|Connection|timed out/, "bağlantı koptu"],
];
const UYARI = /^⚠️ (kapak üretilemedi|kapak yüklenemedi|ilk yorum atılamadı|altyazı düğmesi|bölüm atlandı|Pod yüklemenin hemen ardından kapanmış)/gm;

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
export async function videoHaberi(o, is, body) {
  const id = String(body.id);
  if ((await o.env.CHAT_MEMORY.get(SON)) === id) return;
  await o.env.CHAT_MEMORY.put(SON, id, { expirationTtl: 86400 });
  await ekibeSoyle(o, haberSatiri(is, body));
}

/** 15 dakikalık tur: gidemeyenler yeniden yollanır. Liste önce boşalır ki yolda kesilen tur aynı haberi her seferinde yinelemesin. */
export async function kalanHaberler(o) {
  const kalan = await o.env.CHAT_MEMORY?.get(KALAN, { type: "json" });
  if (!kalan?.length) return;
  await o.env.CHAT_MEMORY.delete(KALAN);
  for (const { mesaj, satir } of kalan) await (mesaj ? sonucuSoyle(o, mesaj) : ekibeSoyle(o, satir));
}
