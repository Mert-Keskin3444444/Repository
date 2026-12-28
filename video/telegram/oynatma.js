/**
 * Oynatma listeleri (/listeler): dizinin bölümleri ve aynı tarzdaki videolar YouTube'da kendi listesinde toplanır, bir video bitince
 * izleyiciye sıradaki açılır. İkinci video yayına girince liste kurulur, öncekiler de eklenir; sonra her yeni video sona eklenir.
 *
 * Yayına giren video sıraya yazılır (panel.js yayinaGirdi), işi yazar yapar. Kanalda aynı adla liste varsa o kullanılır. Mert'in
 * YouTube'dan sildiği liste yeniden kurulmaz, listeden çıkardığı video geri konmaz. Kayıtlar: liste_sira [{ id, deneme, bekle: bundan önce
 * denenmez }], listeler { "dizi:<id>" ya da "tarz:<ad>": { id, ad, videolar: [videoId: listede görülmüş ya da işi bitmiş], silindi } }, liste_kapali "1".
 */
import { ANA, baglanti, ciz, dugme, e, kisa, yt } from "./panel.js";

const EN_AZ = 2;
const TURDA = 10; // eklemek 50 birim (YouTube günde 10.000 verir): kalanı 15 dakika sonraki tura kalır
const TARZ_GECMISI = 20; // tarz listesi kurulurken eklenen en yeni videolar; dizinin bütün bölümleri girer
const GECILEN = ["videoNotFound", "videoAlreadyInPlaylist", "playlistContainsMaximumNumberOfVideos"]; // yeniden denemek değiştirmez
const BEKLEME_SAAT = [1, 6, 24]; // YouTube geri çevirince; sonra bırakılır, videoyu tarzının bir sonraki videosu listeye taşır
const SAKLA = 200;
const EN_COK_SAYFA = 20; // 50 videoluk sayfa, 1 birim; bir çalışmanın 50 istek hakkı var

const oku = async (o, k, v) => (await o.a.kvGet(o.env, k, null, "json")) ?? v;
const yaz = (o, k, v) => o.env.CHAT_MEMORY.put(k, JSON.stringify(v));
const adresi = (id) => `https://www.youtube.com/playlist?list=${id}`;

export async function listeSiraya(o, videoId) {
  const [kapali, sira] = await Promise.all([o.a.kvGet(o.env, "liste_kapali"), oku(o, "liste_sira", [])]);
  if (!kapali && !sira.some((x) => x.id === videoId)) await yaz(o, "liste_sira", [...sira, { id: videoId, deneme: 0 }].slice(-30));
}

const anahtari = (k) => (k.dizi ? `dizi:${k.dizi.id}` : k.tarz ? `tarz:${k.tarz}` : "");

/** Kanaldaki aynı adlı listenin ya da yeni kurulanın (yeni: true) kimliği; olmazsa { hata }. */
async function listeKur(token, ad, aciklama) {
  const eldeki = await yt(token, "playlists?part=snippet&mine=true&maxResults=50");
  if (!eldeki?.items) return { hata: eldeki?.error?.message || "YouTube yanıt vermedi" };
  const ayni = eldeki.items.find((x) => x.snippet?.title === ad);
  if (ayni) return { id: ayni.id };
  const r = await yt(token, "playlists?part=snippet,status", { method: "POST", body: JSON.stringify({ snippet: { title: ad, description: aciklama, defaultLanguage: "tr" }, status: { privacyStatus: "public" } }) });
  return r?.id ? { id: r.id, yeni: true } : { hata: r?.error?.message || "YouTube yanıt vermedi" };
}

const nedeni = (r) => r?.error?.errors?.[0]?.reason;
/** YouTube'daki listede duran videolar: { idler } ya da { neden }. Yarım okunan liste okunmamış sayılır. */
async function icindekiler(token, id) {
  const idler = [];
  for (let sayfa = "", n = 0; n < EN_COK_SAYFA; n++) {
    const r = await yt(token, `playlistItems?part=contentDetails&maxResults=50&playlistId=${id}${sayfa && `&pageToken=${sayfa}`}`);
    if (!Array.isArray(r?.items)) return { neden: nedeni(r) || "okunamadi" };
    idler.push(...r.items.map((x) => x.contentDetails?.videoId).filter(Boolean));
    if (!(sayfa = r.nextPageToken || "")) return { idler };
  }
  return { neden: "cok_uzun" };
}

/** Listenin eksik videolarını ekler: { liste, yarim: kalan sonraki tura, olmadi: YouTube geri çevirdi }. */
async function listeyiTamamla(o, token, anahtar, liste, gecmis) {
  const dizi = anahtar.startsWith("dizi:"), kimlik = anahtar.slice(5), yeri = (k) => (dizi ? k.dizi.bolum : k.ts);
  const grup = gecmis.filter((k) => k.videoId && k.durum === "yayinda" && anahtari(k) === anahtar).sort((a, b) => yeri(a) - yeri(b)).slice(dizi ? 0 : -TARZ_GECMISI);
  if (liste?.silindi || grup.length < EN_AZ) return { liste };
  let yeni = false;
  if (!liste) {
    const ham = dizi ? (await oku(o, "diziler", [])).find((d) => d.id === kimlik)?.ad : o.a.TARZLAR[kimlik]?.ad;
    if (!ham) return {};
    const ad = kisa(ham.replace(/[<>]/g, ""), 100);
    const { id, hata, ...x } = await listeKur(token, ad, dizi ? `"${ad}" dizisinin bütün bölümleri, sırasıyla.` : `${ad} videolarının hepsi.`);
    if (hata) return { olmadi: true };
    liste = { id, ad, videolar: [] };
    yeni = Boolean(x.yeni);
  }
  const eksikler = () => grup.filter((k) => !liste.videolar.includes(k.videoId));
  // YouTube aynı videoyu listeye ikinci kez kabul edebilir. Kanalda duran liste doluysa, yanıtı kopan ekleme aslında olduysa ya da yazar kaydetmeden
  // yeniden başladıysa bizim kaydımız eksiktir: eklemeden önce listenin kendisine bakılır. Yeni kurulan boştur, YouTube onu hemen göstermeyebilir.
  if (!yeni && eksikler().length) {
    const { idler, neden } = await icindekiler(token, liste.id);
    if (neden === "playlistNotFound") return { liste: { ...liste, silindi: true } };
    if (!idler) return { liste, olmadi: true };
    liste = { ...liste, videolar: [...new Set([...idler, ...liste.videolar])].slice(-SAKLA) };
    const listede = new Set(idler);
    grup.splice(0, Infinity, ...grup.filter((k) => !listede.has(k.videoId)));
  }
  const eksik = eksikler();
  for (const { videoId } of eksik.slice(0, TURDA)) {
    const r = await yt(token, "playlistItems?part=snippet", { method: "POST", body: JSON.stringify({ snippet: { playlistId: liste.id, resourceId: { kind: "youtube#video", videoId } } }) });
    const neden = nedeni(r);
    if (neden === "playlistNotFound" && !yeni) return { liste: { ...liste, silindi: true } };
    if (!r?.id && !GECILEN.includes(neden)) return { liste, olmadi: true };
    liste = { ...liste, videolar: [...liste.videolar, videoId].slice(-SAKLA) };
  }
  return { liste, yarim: eksik.length > TURDA };
}

const vakti = (x) => !(x.bekle > Date.now());

export async function listeZamanlayici(o) {
  const [kapali, sira] = await Promise.all([o.a.kvGet(o.env, "liste_kapali"), oku(o, "liste_sira", [])]);
  if (kapali || !sira.some(vakti)) return;
  if (!(await o.a.yazaraVer(o.env, "liste", { liste: true }))) await listeleriTamamla(o);
}
/** Sıradaki videoların listelerini tamamlar. Yarım kalan sırada bekler, ilk kurulan liste Mert'e bir kez yazılır. */
export async function listeleriTamamla(o) {
  const [sira, gecmis, listeler, token] = await Promise.all([oku(o, "liste_sira", []), oku(o, "uretim_gecmis", []), oku(o, "listeler", {}), o.a.ytAccessToken(o.env)]);
  if (!token) return;
  const dolu = () => Object.values(listeler).find((x) => x.videolar.length), ilk = !dolu(), sirasi = sira.filter(vakti), kalan = [], bakilan = new Set();
  for (const is of sirasi) {
    const k = gecmis.find((x) => x.videoId === is.id), anahtar = k ? anahtari(k) : "";
    if (!anahtar || bakilan.has(anahtar)) continue;
    bakilan.add(anahtar);
    const { liste, yarim, olmadi } = await listeyiTamamla(o, token, anahtar, listeler[anahtar], gecmis);
    if (liste) listeler[anahtar] = liste;
    if (yarim) kalan.push(is);
    else if (olmadi && BEKLEME_SAAT[is.deneme]) kalan.push({ ...is, deneme: is.deneme + 1, bekle: Date.now() + BEKLEME_SAAT[is.deneme] * 3600000 });
  }
  const bekleyen = (await oku(o, "liste_sira", [])).filter((x) => !sirasi.some((y) => y.id === x.id)); // vakti gelmeyenler ve bu sırada yayına girenler
  await yaz(o, "listeler", listeler);
  await yaz(o, "liste_sira", [...kalan, ...bekleyen]);
  const x = dolu();
  if (ilk && x) await ciz(o, ["📚 <b>İLK OYNATMA LİSTEN KURULDU</b>", `<b>${e(x.ad)}</b> • ${x.videolar.length} video`, "", "Bir video bitince izleyiciye sıradaki açılır. Yeni videoları listelerine sessizce eklerim."], [[baglanti("▶️ Listeyi Aç", adresi(x.id)), dugme("📚 Listelerim", "+/listeler")], [ANA]]);
}

/** Liste komutuysa çalıştırıp true döner. */
export async function listeKomutu(cmd, parts, o) {
  if (cmd !== "/listeler") return false;
  const kv = o.env.CHAT_MEMORY, is = parts[1];
  if (is === "kapat") await kv.put("liste_kapali", "1");
  else if (is === "ac") await kv.delete("liste_kapali");
  // Az önce yazılan değer KV'den eski okunabilir: ekran onu elden alır.
  const kapali = is === "kapat" || (is !== "ac" && Boolean(await o.a.kvGet(o.env, "liste_kapali")));
  const listeler = Object.values(await oku(o, "listeler", {})).filter((x) => !x.silindi).slice(-20);
  await ciz(
    o,
    [
      "📚 <b>OYNATMA LİSTELERİ</b>",
      "Dizinin bölümleri ve aynı tarzdaki videolar YouTube'da tek listede toplanır, bir video bitince sıradaki açılır.",
      "",
      ...(listeler.length ? listeler.map((x) => `• <a href="${adresi(x.id)}">${e(x.ad)}</a> • ${x.videolar.length} video`) : ["Henüz liste yok. Bir dizinin ya da tarzın ikinci videosu yayına girince kurarım."]),
      "",
      kapali ? "⚪ Yeni videoları listelere eklemiyorum." : "🟢 Yeni videoları kendiliğimden ekliyorum.",
    ],
    [[dugme(kapali ? "⚪ Kendiliğinden ekle" : "🟢 Kendiliğinden ekler", `/listeler ${kapali ? "ac" : "kapat"}`)], [dugme("⬅ Videolarım", "/videolar"), ANA]]
  );
  return true;
}
