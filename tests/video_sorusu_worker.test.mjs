// Videoların kendisi sorulunca ("en çok izlenen hangisi", "sıradaki ne zaman çıkacak") yanıt kayıttan ve YouTube'un sayılarından kurulur.
import assert from "node:assert/strict";
import { test } from "node:test";
import { gunCevabi, gunSorusu } from "../video/telegram/gun_sorusu.js";
import { gunSaat, kisaZaman, tamZaman } from "../video/telegram/zaman_yaz.js";

const SORULAR = {
  kunye: ["son videonun adı ne", "son video hangisi", "son videonun başlığı neydi", "son video kaç saniye", "son videonun tarzı ne", "son video ne zaman çıktı", "son video kaça mal oldu", "son video ne hakkındaydı", "en son ne zaman video yükledik", "son videonun adını söyle", "son videoyu ne zaman attık", "son video ne kadara mal oldu", "en son ne zaman yükledin"],
  izlenen: ["son video kaç beğeni aldı", "son videoya kaç yorum geldi", "son videoya yorum geldi mi", "dünkü video kaç izlendi", "bu haftaki videolar kaç izlendi", "dün çıkan video kaç beğeni aldı", "son vidyo kaç izlendi", "kaç izlendi son video", "dün attığımız video kaç izlendi", "son video beğenildi mi", "son üç video kaç izlendi", "son 5 video kaç yorum aldı"],
  kanal: ["dün videolar kaç izlendi", "bugün videolar ne kadar izlendi"], // o gün gelen izlenme sorulur, o gün çıkan videolarınki değil
  enler: ["en çok izlenen videom hangisi", "en az izlenen video hangisi", "en çok beğenilen videomuz ne", "en çok yorum alan video hangisi", "en iyi videom hangisi", "en pahalı video hangisi", "hangi video en çok izlendi", "bu haftanın en çok izlenen videosu hangisi", "yapımı en uzun süren video hangisi", "hangi videom daha çok izlendi", "en çok izlenen hangisi"],
  kiyas: ["son iki videoyu kıyasla", "son 3 videoyu karşılaştır", "iki videoyu kıyaslar mısın"],
  tutan: ["en son hangi video tuttu", "son tutan video hangisi"],
  toplam: ["toplam kaç video var", "kanalda kaç video var", "kaç videomuz var", "şimdiye kadar kaç video yaptık"],
  siradaki: ["sıradaki video ne", "sıradaki video ne zaman çıkacak", "bir sonraki video ne zaman", "yeni video var mı", "bugün video çıkacak mı", "şu an hangi video üretiliyor", "ne üretiliyo şu an", "akşam video çıkacak mı", "bugünkü video ne zaman", "video ne zaman çıkacak", "şimdi hangi videoyu yapıyon", "sıradaki ne"],
  sureler: ["videolar kaç saniye oluyo", "video kaç saniye sürüyo", "bi sonraki video kaç saniye olcak"],
  ogunku: ["dünkü video kaçta çıktı", "bugünkü video ne zaman çıktı", "önceki günkü video neydi", "dün çıkan video hangisiydi"],
  kacGundur: ["kaç gündür video çıkmıyo", "ne zamandır video atmıyoruz"],
  gizliler: ["kaç gizli video var", "hangi videolar gizli", "gizli video var mı"],
  begeniToplam: ["toplam kaç beğeni aldık", "yorum sayısı kaç"],
  enUzun: ["en uzun videomuz kaç saniye", "en kısa video hangisi"],
  cikacak: ["yarın ne atıyoruz", "bugün ne atıcaz", "yarınki video ne", "bugün hangi videolar çıkacak", "yarın kaç video çıkacak", "yarın ne çıkacak", "yarın video var mı", "yarın hangi video yayınlanacak"],
  podSuresi: ["pod bugün kaç saat çalıştı", "vds bugün ne kadar açık kaldı", "pod kaç saattir açık", "bu ay pod toplam kaç saat çalıştı"],
  saat: ["saat kaç", "bugün günlerden ne", "bugün ayın kaçı", "saat kaç oldu", "bugün ne günü"],
};
const BASKA = [
  "yarın ne yapalım", "yarın izmir e gidiyoruz", "akşam ne yesek", "kaç saniyelik video yapalım", "30 saniyelik video yapıyoruz", "hangi sahne kötüydü",
  "gizli videoları aç", "gizli ajan videosu yap", "gizli bir kapı var mı", "kaç gündür yağmur yağmıyor", "yorum sayısını artır", "kuyruk ne güzel", "dünkü video çok güzeldi",
  "iki kediyi karşılaştır", "elma ile armutu kıyasla", "iki videoyu birleştir", "son anda topu kim tuttu", "hangi takım tuttu",
  "yarın ne olacak", "yarın hava nasıl olacak", "yarın kaç video yapalım", "yarın 3 video çıksın", "yarın sınavım var", "yarın kaç misafir gelecek",
  "son videonun adını değiştir", "son videonun başlığı ne olsun", "son videoyu sil", "son video niye kısa", "son videoya müzik ekle", "son videoya yorum yaz", "son videonun yorumlarını oku", "son sahne kaç saniye", "video kaç saniye olsun", "en az izlenen videoyu sil",
  "en iyi video nasıl yapılır", "en çok izlenen video konuları neler", "en uzun video kaç dakika olur", "youtube'da en çok izlenen video hangisi", "rakibin en çok izlenen videosu hangisi", "en pahalı araba hangisi", "en iyi arkadaşım kim", "en güzel çiçek hangisi",
  "kaç kedi var", "yeni video ne yapalım", "yeni video ne olsun", "yeni video yap", "yeni video fikri var mı", "sıradaki videoyu başlat", "sıradaki müşteri ne istiyor", "sıradaki yolcu ne zaman gelecek", "sonraki videoda ne yapalım", "her gün saat 3'te video çıksın",
  "pod kaç saat çalışsın", "çamaşır makinesi kaç saat çalıştı", "pod kaç para", "saat kaçta başlayalım", "saat kaç gibi yayınlasak iyi olur", "saatçi dükkanında kaç saat var", "dün gece saat kaçta uyudun", "son otobüs ne zaman geldi", "son trenin adı ne", "dünkü video çok kötüydü",
  "son üç videoyu sil", "son 3 videoya müzik ekle", "son iki gün çok yoruldum", "daha çok izlenen video yap", "kadın videoda ne yapıyor", "karakter ne zaman gelecek", "misafir ne zaman gelecek", "sıradaki kim", "video ne zaman silinecek", "kim ne yapıyorsun dedi", "hangi filmi izliyorsun", "en son ne zaman yağmur yağdı",
];

test("video soruları türüyle tanınır; iş emri, hikâye ve başka nesnenin sorusu tanınmaz", () => {
  for (const [tur, l] of Object.entries(SORULAR)) for (const s of l) assert.equal(gunSorusu(s), tur, s);
  for (const s of BASKA) assert.equal(gunSorusu(s), "", s);
});

const SIMDI = Date.parse("2027-01-06T10:00:00Z"), SAAT = 3600000; // Çarşamba, İstanbul'da 13:00
const GECMIS = [
  { baslik: "Hatalı", durum: "hata", ts: SIMDI - SAAT, dk: 2, usd: 0.2, sure: 15 },
  { baslik: "Yağmurda Kedi", durum: "onay", ts: SIMDI - 2 * SAAT, dk: 26, usd: 1.9, sure: 75, res: "1080p60", tur: "short", tarz: "sinematik", videoId: "y1" },
  { baslik: "Kar Topu", durum: "yayinda", ts: SIMDI - 30 * SAAT, dk: 65, usd: 4.75, sure: 15, res: "720p60", tur: "video", videoId: "k1" },
  { baslik: "Ucuz", durum: "silindi", ts: SIMDI - 24 * 9 * SAAT, dk: 10, usd: 0.7, sure: 10, videoId: "u1" },
];
const video = (id, title, once, viewCount, likeCount, commentCount, privacyStatus = "public") => ({ id, snippet: { title, publishedAt: new Date(SIMDI - once * SAAT).toISOString() }, statistics: { viewCount, likeCount, commentCount }, status: { privacyStatus } });
const KANAL = [video("g1", "Gizli", 1, 0, 0, 0, "private"), video("v1", "Yeni", 3, 4, 1, 0), video("v2", "Dünkü", 26, 300, 20, 2), video("v3", "Dünkü İki", 30, 1200, 15, 9), video("v4", "Eski", 24 * 9, 90, 50, 1)];

async function sor(metin, { kv = {}, hesap = {}, token = "t", env = {}, kanal = KANAL } = {}) {
  const ag = globalThis.fetch;
  globalThis.fetch = async (url) => {
    const u = String(url);
    if (!token) throw new Error("ağ");
    return Response.json(u.includes("/channels") ? { items: [{ id: "k", statistics: { subscriberCount: 5, viewCount: 1594, videoCount: 4 }, contentDetails: { relatedPlaylists: { uploads: "UU1" } } }] }
      : u.includes("/playlistItems") ? { items: kanal.map((v) => ({ contentDetails: { videoId: v.id } })) } : { items: kanal });
  };
  const o = { env, a: { kvGet: async (_, k, yok = null) => ({ uretim_gecmis: GECMIS, ...kv })[k] ?? yok, ytAccessToken: async () => token } };
  try { return (await gunCevabi(o, gunSorusu(metin), metin, hesap, SIMDI)).join(" "); } finally { globalThis.fetch = ag; }
}

test("o günün videosu, kaç gündür çıkmadığı, gizliler, en uzunu ve beğeni toplamı kayıttan söylenir", async () => {
  assert.equal(await sor("dünkü video kaçta çıktı"), 'Dün biten video "Kar Topu", saat 07:00, yayında.');
  assert.equal(await sor("önceki günkü video neydi"), 'Önceki gün biten video yok. Son biten video "Yağmurda Kedi" (06.01 11:00).');
  assert.equal(await sor("kaç gündür video çıkmıyo"), 'Son video bugün bitti: "Yağmurda Kedi" (06.01 11:00), onayını bekliyor. Herkese açılan son video 1 gün önce: "Kar Topu" (05.01 07:00).');
  assert.equal(await sor("kaç gizli video var"), 'Üretim kaydımda gizli duran video yok. Onayını bekleyen 1 video da sen onaylayana kadar gizli: "Yağmurda Kedi" (06.01 11:00). Açmak için: /onaylar');
  assert.equal(await sor("en uzun videomuz kaç saniye"), 'Kaydımdaki en uzun video 1 dakika 15 saniye: "Yağmurda Kedi" (06.01 11:00).');
  assert.match(await sor("videolar kaç saniye oluyo"), /^Son \d video 10 saniye ile 1 dakika 15 saniye arasında\. Başka süre/);
  assert.match(await sor("bi sonraki video kaç saniye olcak", { hesap: { sirada: ["Bir"], siradaSn: [30] } }), /^İlk sıradaki "Bir" 30 saniye olacak\./);
  assert.match(await sor("yarının konusu ne", { hesap: { sirada: ["Bir"] } }), /^Kuyrukta 1 video var, ilk sıradaki "Bir"\./);
  assert.equal(await sor("toplam kaç beğeni aldık"), "Herkese açık 4 videoda toplam 86 beğeni var.");
  assert.equal(await sor("yorum sayısı kaç"), "Herkese açık 4 videoda toplam 12 yorum var.");
  assert.match(await sor("kuyruk ne durumda", { hesap: { sirada: ["Bir", "İki"] } }), /^Kuyrukta 2 video var, ilk sıradaki "Bir"\./);
});

test("o gün çıkacaklar takvimden, kuyruktan ve otopilottan söylenir; para hesabı yanıt diye verilmez", async () => {
  const yarin = Date.parse("2027-01-07T09:00:00Z"), kv = { yayin_plani: [{ videoId: "y1", ts: yarin }, { videoId: "k1", ts: SIMDI - SAAT }] }, hesap = { sirada: ["Martı", "Ayı"], planli: [{ ad: "Martı", ts: yarin + 8 * SAAT }] };
  assert.equal(await sor("yarın kaç video çıkacak", { kv, hesap }), 'Yarın 2 video herkese açılacak: "Yağmurda Kedi" saat 12:00, "Martı" saat 20:00. Kuyrukta saati yazılmamış 1 video var.');
  assert.equal(await sor("bugün hangi videolar çıkacak", { kv: { otopilot_deneme: { bas: 1 } }, env: { DENEME_SAATLERI: "09:00,15:00,21:00" } }), "Bugün için saati yazılmış video yok. Ekibin deneme videoları bugün 15:00, 21:00 için kurulu, her saatte bir video üretilir.");
});

test("son videonun künyesi tek cümlede; üretilemeyen iş son video sayılmaz", async () => {
  assert.equal(await sor("son videonun adı ne"), 'Son video "Yağmurda Kedi": 1 dakika 15 saniye, dikey, 1080p60, tarzı Sinematik. 06.01 11:00 bitti, onayını bekliyor. Yapımı 26 dakika sürdü, $1.90 tuttu.');
  assert.equal(await sor("son video kaç saniye", { kv: { uretim_gecmis: [] } }), "Daha biten video yok.");
});

test("izlenme, beğeni ve yorum YouTube'dan okunur; gizli video sayılmaz, YouTube susarsa sayı uydurulmaz", async () => {
  assert.equal(await sor("son video kaç beğeni aldı"), 'Yayındaki son video "Yeni": 4 izlenme, 1 beğeni, 0 yorum.');
  assert.equal(await sor("dünkü video kaç izlendi"), 'Dün yayına giren 2 video toplam 1.500 kez izlendi: "Dünkü" 300 izlenme, 20 beğeni; "Dünkü İki" 1.200 izlenme, 15 beğeni.');
  assert.equal(await sor("bugünkü video kaç izlendi"), 'Bugün yayına giren video "Yeni": 4 izlenme, 1 beğeni, 0 yorum.');
  assert.match(await sor("önceki günkü video kaç izlendi"), /^Önceki gün herkese açılan video yok\. Yayındaki son video "Yeni"/);
  assert.equal(await sor("son iki video kaç izlendi"), 'Yayındaki son 2 video toplam 304 kez izlendi: "Yeni" 4 izlenme, 1 beğeni; "Dünkü" 300 izlenme, 20 beğeni.');
  for (const s of ["son video kaç izlendi", "en çok izlenen video hangisi"]) assert.equal(await sor(s, { token: "" }), "YouTube şu an yanıt vermiyor, sayıyı okuyamadım.");
});

test("en çok, en az, en pahalı: yeni çıkan video en kötü sanılmaz", async () => {
  assert.equal(await sor("en çok izlenen videom hangisi"), 'Son 4 videonun içinde en çok izlenen "Dünkü İki": 1.200 izlenme, 15 beğeni, 9 yorum (05.01 07:00). https://youtu.be/v3');
  assert.match(await sor("en çok beğenilen video hangisi"), /en çok beğenilen "Eski"/);
  assert.match(await sor("en çok yorum alan video hangisi"), /en çok yorum alan "Dünkü İki"/);
  assert.equal(await sor("en az izlenen video hangisi"), 'Son 3 videonun içinde en az izlenen "Eski": 90 izlenme, 50 beğeni, 1 yorum (28.12 13:00). Son bir günde çıkanları saymadım, daha yeniler. https://youtu.be/v4');
  assert.match(await sor("bu haftanın en çok izlenen videosu hangisi"), /^Bu hafta yayına giren 3 videonun içinde en çok izlenen "Dünkü İki"/);
  assert.match(await sor("geçen ay en çok izlenen video"), /^Geçen ay yayına giren tek video var, "Eski"/);
  assert.equal(await sor("en pahalı video hangisi"), 'Kaydımdaki 3 videonun en pahalısı "Kar Topu": $4.75 tuttu, yapımı 1 saat 5 dakika sürdü (05.01 07:00).');
  assert.match(await sor("en ucuz video hangisi"), /en ucuzu "Ucuz": \$0\.70/);
});

test("toplam video sayısı kanaldan ve üretim kaydından söylenir", async () => {
  assert.equal(await sor("toplam kaç video var"), "Kanalında herkese açık 4 video var. Üretim kaydımda 28.12 13:00 tarihinden beri 3 biten video var, 1 tanesi onayını bekliyor, 1 tanesi YouTube'dan silinmiş.");
  assert.match(await sor("toplam kaç video var", { token: "" }), /^Üretim kaydımda .* YouTube şu an yanıt vermiyor/);
});

test("sıradaki video: süren üretim, kuyruk, zamanlanmış yayın ve sıradaki deneme", async () => {
  const env = { DENEME_SAATLERI: "09:00,15:00,21:00" }, kv = { otopilot_deneme: { bas: 1 }, yayin_plani: [{ videoId: "k1", ts: SIMDI - SAAT }, { videoId: "y1", ts: SIMDI + 5 * SAAT }] };
  assert.equal(await sor("sıradaki video ne zaman çıkacak", { env, kv, hesap: { uretilen: { ad: "Altı", yuzde: 40 }, sirada: ["Yedi", "Sekiz"], acik: [4.39] } }),
    'Şu an "Altı" üretiliyor, %40 bitti. Kuyrukta 2 video var, ilk sıradaki "Yedi". "Yağmurda Kedi" 06.01 18:00 saatinde herkese açılacak. Sıradaki deneme bugün saat 15:00.');
  assert.match(await sor("sıradaki video ne", { hesap: { sirada: ["Yedi"], acik: [] } }), /ilk sıradaki "Yedi"\. Pod kapalı, kuyruk sen podu açınca başlar\./);
  assert.doesNotMatch(await sor("sıradaki video ne", { kv: { otopilot: { acik: true, mod: "saat", saatler: ["10:00"] } }, hesap: { sirada: ["Yedi"], acik: [] } }), /Pod kapalı/); // açık otopilot podu kendi açar
  assert.equal(await sor("yeni video var mı"), "Sırada bekleyen video yok.");
});

test("pod süresi tutulan paradan, açık kaldığı süre RunPod'dan", async () => {
  const kv = { pod_harcama: { gunler: { "2027-01-05": 4.39, "2027-01-06": 7.3167 } } };
  assert.equal(await sor("pod bugün kaç saat çalıştı", { kv }), "Bugün pod yaklaşık 1 saat 40 dakika açık kaldı, $7.32 tuttu.");
  // Kart değişti (2 Ocak 2027, A40): saat paradan değil, tutulan süreden okunur.
  assert.equal(await sor("pod bugün kaç saat çalıştı", { kv: { pod_harcama: { gunler: { "2027-01-06": 0.885 }, sureler: { "2027-01-06": 1.5 } } } }), "Bugün pod yaklaşık 1 saat 30 dakika açık kaldı, $0.89 tuttu.");
  assert.equal(await sor("dün pod ne kadar çalıştı", { kv, hesap: { acik: [4.39] } }), "Dün pod yaklaşık 1 saat açık kaldı, $4.39 tuttu.");
  assert.equal(await sor("pod bugün kaç saat çalıştı"), "Bugün pod hiç açılmadı.");
  for (const [acikSn, sozu] of [[7200, "2 saattir"], [4800, "1 saat 20 dakikadır"]]) assert.equal(await sor("pod kaç saattir açık", { hesap: { acik: [4.39], acikSn } }), `Pod ${sozu} açık.`);
  assert.equal(await sor("pod kaç saattir açık", { hesap: { acik: [4.39], acikSn: 20 } }), "Pod daha yeni açıldı.");
  assert.equal(await sor("pod kaç saattir açık", { hesap: { acik: [] } }), "Pod şu an kapalı.");
});

test("saat ve gün Türkiye'ye göre; elle yazılan zaman Intl'in yazdığıyla aynı", async () => {
  assert.equal(await sor("saat kaç"), "Saat 13:00, bugün 6 Ocak 2027 Çarşamba.");
  assert.equal(await sor("bugün günlerden ne"), "Bugün 6 Ocak 2027 Çarşamba.");
  const bicim = (x) => new Intl.DateTimeFormat("tr-TR", { timeZone: "Europe/Istanbul", ...x }), tam = bicim({ dateStyle: "full", timeStyle: "short" }), kisa = bicim({ day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }), gun = bicim({ weekday: "long", hour: "2-digit", minute: "2-digit" });
  for (let i = 0; i < 2000; i++) {
    const t = SIMDI + i * 7919 * 60000;
    assert.deepEqual([tamZaman(t), kisaZaman(t), gunSaat(t)], [tam.format(t), kisa.format(t), gun.format(t)]);
  }
});

test("videolar günde aldıkları izlenmeyle kıyaslanır, tutan video öbürlerinin ortancasına göre bulunur", async () => {
  const iki = await sor("son iki videoyu kıyasla");
  assert.match(iki, /"Yeni".*4 izlenme.*"Dünkü".*300 izlenme.*"Dünkü" önde.*daha oturmadı/s);
  assert.doesNotMatch(iki, /Dünkü İki/);
  const eskiler = [90, 100, 110, 95, 105, 98].map((n, i) => video(`e${i}`, `Eski ${i}`, 24 * (5 + i), n, 1, 0));
  const tutan = await sor("en son hangi video tuttu", { kanal: [video("a", "Yeni", 3, 4, 1, 0), video("b", "Patlayan", 24 * 4, 900, 40, 3), ...eskiler] });
  assert.match(tutan, /En son tutan video "Patlayan".*900 izlenme/);
  assert.match(await sor("en son hangi video tuttu", { kanal: eskiler }), /belirgin çok izlenen yok/);
});
