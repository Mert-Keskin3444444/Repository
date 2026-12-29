/**
 * Devir rehberi (/devir): Mert'in botu tek başına kullanırken bilmesi gerekenler, altı kısa sayfa. "Sohbete Gönder" hepsini tek mesaj yapar: bot
 * susarsa ekran açılmaz, mesaj sohbette durur.
 *
 * Disk kirası: RunPod'daki ağ diski hiç video yapılmasa da ücret yazar ve bakiye sıfırda kalırsa silinebilir. diskZamanlayici günde bir bakar,
 * bakiye UYARI_GUN günlük kiranın altına inince haber verir; "bakiye azaldı" uyarısı (/uyari) kirayı bilmez, ama kapatılırsa bu da susar.
 */
import { ANA, ayarlar, baglanti, ciz, dugme, gun, hesap, ist, para } from "./panel.js";
import { agDiskleri } from "./runpod.js";

const KAYIT = "disk_kira"; // { gun, usd }: son bakılan gün ve o günün kirası
const UYARI_GUN = 3;
const UYARI_SAATI = 10; // haber gündüz gelsin
// Dolar / GB / ay. Standart: docs.runpod.io/accounts-billing/billing. Hızlı disk (HIGH_PERFORMANCE) orada yazmıyor, faturadan: 700 GB günde $3,27.
const GB_AY = { STANDARD: 0.07, HIGH_PERFORMANCE: 0.14 };

const BAKIYE = baglanti("💳 Bakiye Yükle", "https://www.runpod.io/console/user/billing");
const gunlukKira = (diskler) => diskler.reduce((t, d) => t + (d.size * (GB_AY[d.type] || GB_AY.HIGH_PERFORMANCE)) / 30, 0);
const yetenGun = (bakiye, kira) => Math.max(0, Math.floor(bakiye / kira));
const dayanir = (bakiye, kira) => (bakiye < kira ? "bir gün bile dayanmaz" : `yaklaşık ${yetenGun(bakiye, kira)} gün dayanır`);

const SAYFALAR = {
  para: {
    ad: "💽 Para ve Disk",
    satirlar: [
      "RunPod'daki disk hiç video yapmasan da her gün ücret yazar. Modeller, motor ve videoların asılları orada durur.",
      "Bakiye sıfırda kalırsa RunPod diski silebilir. Silinen disk geri gelmez, bot da onsuz video yapamaz.",
      `Bakiye ${UYARI_GUN} günlük disk kirasının altına inince sana yazarım. RunPod'un ödeme sayfasında Auto-pay'i açarsan bakiye kendiliğinden yüklenir.`,
      "Botun kendisi, senaryo yazarı ve yayın ücretsizdir.",
    ],
    tuslar: [[BAKIYE, dugme("🔔 Bakiye Uyarısı", "/uyari")]],
  },
  baglanti: {
    ad: "🔑 Bağlantı Bozulunca",
    satirlar: [
      "YouTube ya da Groq koparsa bir saat içinde ben yazarım, mesajdaki düğme seni adım adım götürür.",
      "📺 <b>YouTube</b>: izin verirsin, son açılan sayfanın adresini bana gönderirsin. \"7 gün sonra kapatır\" dersem önce Google'da uygulamayı yayınla.",
      "🧠 <b>Groq</b> ve 🖥 <b>RunPod</b>: yeni anahtarı alıp bana gönderirsin. Dener, şifreler, mesajını silerim.",
      "🐙 <b>GitHub</b>: jetonun son günü vardır. Bitince videolar sürer, ama kendimi onaramam, kapanırsam da geç uyanırım.",
      "☁️ <b>Cloudflare</b>: GitHub'daki anahtarı biterse beni kimse uyandıramaz. On dört gün kala yazarım, mesajdaki üç düğmeye sırayla basarsın.",
      "📲 <b>TikTok ve Instagram</b>: Sosyal Medya ekranında kopan hesabı yeniden bağlarsın.",
    ],
    tuslar: [[dugme("🔑 Anahtarlar", "/anahtarlar"), dugme("📲 Sosyal Medya", "/sosyal")]],
  },
  sorun: {
    ad: "🧯 Sorun Çıkınca",
    satirlar: [
      "Önce 🩺 Sistem'e bak: kırmızı satır neyin bozuk olduğunu söyler.",
      "📷 <b>Bir ekranda takılırsan</b> (bende, Google'da, Buffer'da, RunPod'da): ekran görüntüsünü bana at. Ne olduğunu ve neye basacağını söylerim.",
      "🤖 <b>Bot susarsa</b>: ayrı bir nöbetçi beş dakikada görür, beni uyandırır ve sana yazar. Yarım saatte uyanmazsam onun mesajındaki Cloudflare düğmesine bas, bir önceki sürümün yanındaki üç noktadan Rollback'i seç.",
      "🖥 <b>Pod açık kalırsa</b>: bana \"hepsini kapat\" yaz. Ben de susmuşsam RunPod'daki pod listesinden kapat.",
      "🎞 <b>Video hata verirse</b>: Üretilenler'den videoyu aç, Aynısını Yeniden Üret'e bas. Yalnız yükleme düştüyse Yalnız Yüklemeyi Tekrarla çıkar.",
      "🎛 <b>Video güzel ama sesi, müziği ya da altyazısı olmadıysa</b>: videonun kartında Çizmeden Düzelt'e bas. Görüntü yeniden çizilmez, yenisi gizli yüklenir.",
      "🎬 <b>Yalnız bir sahnesi olmadıysa</b>: aynı kartta Sahneyi Değiştir'e bas, sahneyi seç, ne istediğini yaz. Önce ücretsiz taslağını gösteririm, sonra yalnız o sahne baştan çizilir.",
      "🛡 <b>Kusurlu video kendiliğinden açılmasın istersen</b>: Yayın Modu'ndan Kalite Kapısı'nı aç. Kusurlusu gizli kalır, önce sana gelir.",
      "🔧 <b>Ekran bozuksa</b>: hatayı kendim onarmayı denerim. Onarımdan sonra garip bir şey olursa Kendini Onarma'dan geri alırsın.",
    ],
    tuslar: [
      [dugme("🩺 Sistem", "/sistem"), dugme("🔧 Kendini Onarma", "/onarim")],
      [dugme("🎞 Üretilenler", "/gecmis"), dugme("🖥 Podlar", "/podlar")],
      [baglanti("🌐 RunPod Podları", "https://console.runpod.io/pods"), baglanti("↩️ Cloudflare Sürümleri", "https://dash.cloudflare.com/?to=/:account/workers/services/view/mert-engine-telegram/production/deployments")],
    ],
  },
  yedek: {
    ad: "💾 Yedek Alma",
    satirlar: [
      "⚙️ <b>Ayarların</b>: her pazar akşamı tek dosya olarak bu sohbete gelir. Geri yüklemek için dosyayı bana gönder, önce ne değişeceğini gösteririm.",
      "🎬 <b>Videoların</b>: yedek dosyasında video yoktur. Sevdiklerini YouTube Studio'dan indir, videonun yanındaki üç noktada İndir yazar.",
      "🧩 <b>Kod</b>: aşağıdaki düğme bütün kodu tek dosya olarak indirir. Bir kopyası bilgisayarında dursun.",
    ],
    tuslar: [[dugme("💾 Yedek", "/yedek"), baglanti("🎬 YouTube Studio", "https://studio.youtube.com")], [baglanti("🧩 Kodu İndir", "https://github.com/Mert-Keskin3444444/Repository/archive/refs/heads/feat/evrim-motoru.zip")]],
  },
  key: {
    ad: "👥 Başkasına Açma",
    satirlar: [
      "Bana yalnız key'i olan girer. Kurucu key'in yalnız bu Telegram hesabında geçer, bir kez girersin, oturumun kapanmaz. Unutursan ben gösteririm.",
      "🔑 <b>Key açmak</b>: Key'ler ekranında türünü ve süresini seç, Kişiye Gönder'e bas. Süre kişi girince başlar, her key tek kişiliktir.",
      "👤 <b>Kullanıcı</b> yalnız video konusu ister. Sen kabul etmeden hiçbir şey üretilmez.",
      "🛡 <b>Admin</b> video hazırlar. Pod ve yayın izni kapalı gelir, açarsan senin bakiyenle üretir ve kanalına yayınlar.",
      "🚫 <b>Durdurmak</b>: key'in kartında Kapat'a bas, kişi o anda dışarıda kalır.",
    ],
    tuslar: [[dugme("🔑 Key'ler", "/key")]],
  },
  yapma: {
    ad: "⛔ Sakın Yapma",
    satirlar: [
      "RunPod'da <b>video-modeller</b> adlı diski silme.",
      "BotFather'da botun anahtarını yenileme: sakladığım bütün anahtarlar okunamaz olur, eski yedekler yüklenmez, daha girilmemiş key'ler geçmez.",
      "Telegram hesabını silip yenisini açma: seni o hesaptan tanırım. Numaranı Telegram'ın ayarlarından değiştirirsen hesabın aynı kalır.",
      "Cloudflare'de adı <b>mert-engine</b> ile başlayan iki uygulamayı silme.",
      "GitHub'daki depoyu silme ya da gizliye alma: pod kodu oradan şifresiz alır.",
    ],
    tuslar: [],
  },
};

/** Sayfanın satırları, ekran görüntüsü yardımı için. */
export const devirBilgisi = (sayfa) => SAYFALAR[sayfa].satirlar;

async function durumSatiri(o) {
  const [h, diskler] = await Promise.all([hesap(o), agDiskleri(o.env).catch(() => null)]);
  const kira = diskler && gunlukKira(diskler);
  if (!h || h.bakiye === null || !kira) return null;
  return `💽 Bakiye <b>${para(h.bakiye)}</b>, disk günde ${para(kira)}. Hiç video yapmasan <b>${dayanir(h.bakiye, kira)}</b>.`;
}

const BASLIK = "📘 <b>TEK BAŞINA KULLANMA</b>";
const madde = (s) => `• ${s}`;

/** Rehber komutuysa çalıştırıp true döner. */
export async function devirKomutu(cmd, parts, o) {
  if (cmd !== "/devir") return false;
  const [, sayfa] = parts;
  if (Object.hasOwn(SAYFALAR, sayfa || "")) {
    const { ad, satirlar, tuslar } = SAYFALAR[sayfa];
    await ciz(o, [`<b>${ad}</b>`, "", sayfa === "para" ? await durumSatiri(o) : null, ...satirlar.map(madde)], [...tuslar, [dugme("⬅ Tek Başına Kullanma", "/devir"), ANA]]);
  } else if (sayfa === "hepsi") {
    await ciz({ ...o, messageId: null }, [BASLIK, ...Object.values(SAYFALAR).flatMap(({ ad, satirlar }) => ["", `<b>${ad}</b>`, ...satirlar.map(madde)])], [[BAKIYE, dugme("📘 Aç", "+/devir")]]);
  } else {
    await ciz(
      o,
      [BASLIK, "Bot kimseye bağlı kalmadan çalışır: videoyu yapar, yayınlar, saatte bir bağlantılarını dener.", "", await durumSatiri(o), "", "Merak ettiğin konuyu seç. Sohbete Gönder hepsini tek mesaj yapar, bot sussa da okursun."].filter((x, i, l) => x !== "" || l[i - 1] !== null),
      [...Object.entries(SAYFALAR).map(([k, { ad }]) => dugme(ad, `/devir ${k}`)).reduce((l, t, i) => (i % 2 ? l.at(-1).push(t) : l.push([t]), l), []), [dugme("📌 Sohbete Gönder", "/devir hepsi")], [dugme("⬅ Rehber", "/rehber"), ANA]]
    );
  }
  return true;
}

/** Zamanlayıcıdan 15 dakikada bir çağrılır, günde bir kez bakar. Disk okunamazsa sonraki turda yeniden dener. */
export async function diskZamanlayici(o, bakiye) {
  if (bakiye === null || bakiye === undefined || ist().getUTCHours() < UYARI_SAATI) return;
  if ((await o.a.kvGet(o.env, KAYIT, null, "json"))?.gun === gun(Date.now()) || !(await ayarlar(o)).uyari) return;
  const diskler = await agDiskleri(o.env).catch(() => null);
  if (!diskler) return;
  const usd = gunlukKira(diskler);
  await o.env.CHAT_MEMORY.put(KAYIT, JSON.stringify({ gun: gun(Date.now()), usd })); // önce kayıt: yazılamazsa haber her turda gelirdi
  if (!usd || bakiye >= UYARI_GUN * usd) return;
  await ciz(
    { ...o, acil: true },
    ["💽 <b>BAKİYE DİSK KİRASINA YETMİYOR</b>", `Bakiyen ${para(bakiye)}, disk günde ${para(usd)} yazıyor: hiç video yapmasan ${dayanir(bakiye, usd)}.`, "Bakiye sıfırda kalırsa RunPod diski silebilir. Modeller ve videoların asılları orada, silinirse geri gelmez."],
    [[BAKIYE], [dugme("📘 Ne Yapmalıyım", "+/devir para"), ANA]]
  );
}
