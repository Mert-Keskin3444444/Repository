// Botun onarıcısı ve geliştiricisi. bot_onarim.yml 10 dakikada bir çalıştırır: node tools/onarim/onar.mjs
// Sıra: canlı bot açık mı, geri alma isteği, yeni hatalar, Mert'in yanlış dediği ekranlar, istekleri; hiçbiri yoksa gece, yapamadığı işi yeniden dener;
// o da yoksa kendi kodunda hata arar, günün fikrini yazar ya da kendi kendine konuşma alıştırması yapar.
// Pod açmaz, para harcamaz. Depo ve günlük herkese açıktır: sohbet metni, istek ve hata mesajı yazılmaz.
import { spawnSync } from "node:child_process";
import { rmSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { alistirma, bilgiAlistirmasi } from "./alistirma.mjs";
import { kendiOnarimlari } from "./ders.mjs";
import { elleBitenler } from "./elle_biten.mjs";
import { fikirBul, istekYap } from "./gelistir.mjs";
import { ayniHata, dosyalariOku, hataOnar, kopyada, oynat, testEt } from "./is.mjs";
import { KENDI_DOSYA } from "./kapi.mjs";
import { ornekKaset } from "./ornek.mjs";
import { ozellikCikar } from "./ozellik_yaz.mjs";
import { ortamda, uc, yapayZeka } from "./ortak.mjs";
import { hataAra, yenidenBul } from "./tara.mjs";
import { botuUyandir } from "./uyandir.mjs";
import { yanlisOnar } from "./yanlis.mjs";

const DEPO = process.env.DEPO || fileURLToPath(new URL("../../", import.meta.url));
const DAL = "feat/evrim-motoru";
const GUN = 86400000;
const GUNLUK_IS = 6; // onarim.js'teki sınırla aynı
const BECERI = 4; // onarıcı yeni bir düzeltme öğrenince (hazir_yama.mjs) bir artırılır: eskiden bırakılan hatalara yapay zekâsız bir kez daha bakılır
const ALISTIRMA_ARASI = GUN / 2; // canlı asistanın da kullandığı küçük modelin günlük hakkı yenmesin
const YARIM_MS = 2 * 3600000; // onarıcı iş ortasında kapandıysa
const GECE = Number(process.env.GECE_SAATI || 20), GECE_ARASI = 4 * 3600000; // UTC 20-24 (İstanbul 23-03): günün kullanılmayan yapay zekâ hakkı nasılsa yanacak
const bekle = (ms) => new Promise((r) => setTimeout(r, ortamda("ARA_MS") ? Number(ortamda("ARA_MS")) : ms));

function git(...a) {
  const s = spawnSync("git", ["-c", "user.name=Mert Engine Bot", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com", ...a], { cwd: DEPO, encoding: "utf8", maxBuffer: 1 << 28 }); // taşan çıktı sessizce "olmadı" sayılırdı
  return { ok: s.status === 0, cikti: (s.stdout || "").trim() };
}
/** Botun dosyaları bir commit'teki hâliyle: testlerin değişiklikten önce de kalıp kalmadığına bununla bakılır. */
const oHali = (ref) => Object.fromEntries(git("ls-tree", "--name-only", ref, "video/telegram/").cikti.split("\n").filter((yol) => yol.endsWith(".js")).map((yol) => [yol.split("/").pop(), spawnSync("git", ["show", `${ref}:${yol}`], { cwd: DEPO, encoding: "utf8", maxBuffer: 1 << 26 }).stdout]));
const uzak = () => ortamda("DEPO_ADRESI") || `https://x-access-token:${ortamda("GITHUB_TOKEN")}@github.com/${ortamda("GITHUB_REPOSITORY")}.git`;

async function sonuc(imza, durum, ek = {}) {
  for (let i = 0; i < 3; i++) {
    const r = await uc("/onarim/sonuc", { imza, durum, ...ek }).catch(() => null);
    if (r?.ok) return true;
    await bekle(5000);
  }
  return false;
}

/** Aynı anda süren başka yayın varsa biter: eski kodla yayınlanan sürüm bu yamayı ezmesin. */
async function yayinlarBitsin() {
  if (!ortamda("GITHUB_REPOSITORY")) return;
  for (let i = 0; i < 40; i++) {
    const r = await fetch(`https://api.github.com/repos/${ortamda("GITHUB_REPOSITORY")}/actions/workflows/deploy-worker.yml/runs?per_page=5`, { headers: { Authorization: `Bearer ${ortamda("GITHUB_TOKEN")}` } }).then((x) => x.json()).catch(() => null);
    if (r && !(r.workflow_runs || []).some((x) => x.status !== "completed")) return;
    await bekle(15000);
  }
}

function canliyaAl() {
  const s = spawnSync(process.execPath, ["tools/onarim/yayinla.mjs"], { cwd: DEPO, env: { ...process.env, GITHUB_SHA: git("rev-parse", "HEAD").cikti }, encoding: "utf8", stdio: ["ignore", "inherit", "inherit"], timeout: 900000 });
  return s.status === 0;
}

/** Bu arada dala başka iş girdiyse onun üstüne taşınır; çakışırsa vazgeçilir. */
async function gonder() {
  for (let i = 0; i < 3; i++) {
    if (!git("fetch", "-q", uzak(), DAL).ok) return "Depoya ulaşılamadı";
    if (git("merge-base", "--is-ancestor", "FETCH_HEAD", "HEAD").ok) {
      if (git("push", "-q", uzak(), `HEAD:refs/heads/${DAL}`).ok) return "";
    } else if (!git("rebase", "-q", "FETCH_HEAD").ok) {
      git("rebase", "--abort");
      return "Aynı yerde az önce başka bir değişiklik yapıldı";
    } else {
      const kirmizi = await testEt(DEPO, {}, oHali("FETCH_HEAD"));
      if (kirmizi) return kirmizi;
    }
    await bekle(3000);
  }
  return "Değişiklik depoya gönderilemedi";
}

/** Biz yayınlarken dala başka iş girdiyse ve onun yayını bizden önce bittiyse canlıda eski kod kalır: dalın sonu yeniden yayınlanır. */
async function sonunuYayinla() {
  await yayinlarBitsin();
  if (!git("fetch", "-q", uzak(), DAL).ok || git("rev-parse", "FETCH_HEAD").cikti === git("rev-parse", "HEAD").cikti) return;
  const canli = await uc("/onarim/deneme").then((r) => r.json()).catch(() => null);
  if (canli?.surum === git("rev-parse", "HEAD").cikti && git("merge", "-q", "--ff-only", "FETCH_HEAD").ok) canliyaAl();
}

/** Son commit'i dala gönderip canlıya alır. Canlıda tutmazsa kodu da geri alır. Olduysa { commit }, olmadıysa { hata }. */
async function yayinla() {
  await yayinlarBitsin();
  const hata = await gonder();
  if (hata) {
    git("reset", "-q", "--hard", "HEAD~1");
    return { hata };
  }
  const commit = git("rev-parse", "HEAD").cikti;
  if (canliyaAl()) {
    await sonunuYayinla();
    return { commit };
  }
  git("revert", "--no-edit", "HEAD");
  await gonder();
  return { hata: "Canlıda ekranlar bozuldu, önceki sürüme döndüm" };
}

/** Yeni özellik ekleyen değişiklik, üstüne başka özellik geldiyse geri çevrilemez (liste değişmiştir): özellik listeden çıkarılır. */
function ozelligiCikar(commit) {
  const eklenen = git("show", "--diff-filter=A", "--name-only", "--format=", commit, "--", "video/telegram").cikti.split("\n").map((yol) => yol.split("/").pop().match(KENDI_DOSYA)?.[1]).filter(Boolean);
  const dosyalar = dosyalariOku(`${DEPO}video/telegram`);
  if (eklenen.length !== 1 || !dosyalar[`ozellik_${eklenen[0]}.js`]) return false;
  const { yeni, silinen } = ozellikCikar(dosyalar, eklenen[0]);
  for (const [ad, kod] of Object.entries(yeni)) writeFileSync(`${DEPO}video/telegram/${ad}`, kod);
  for (const ad of silinen) rmSync(`${DEPO}video/telegram/${ad}`);
  git("add", "-A", "video/telegram");
  return git("commit", "-q", "-m", "Botun eklediği özellik geri alındı").ok;
}

async function geriAl(k) {
  const olmadi = async (not) => void (await sonuc(k.imza, "onarildi_kaldi", { not }));
  if (!k.commit || !git("cat-file", "-e", k.commit).ok) return olmadi("Değişikliği depoda bulamadım.");
  if (!git("revert", "--no-edit", k.commit).ok) {
    git("revert", "--abort");
    if (!ozelligiCikar(k.commit)) return olmadi("Üstüne başka değişiklik yapıldığı için kendim geri alamadım.");
  }
  if (await testEt(DEPO, {}, oHali("HEAD~1"))) {
    git("reset", "-q", "--hard", "HEAD~1");
    return olmadi("Eski hâli testlerden geçmedi, olduğu gibi bıraktım.");
  }
  const y = await yayinla();
  return y.hata ? olmadi(`${y.hata}.`) : sonuc(k.imza, "geri_alindi");
}

/** Hata botun kendi yazdığı son değişiklikten önce yok muydu? Öyleyse o değişikliğin kaydı döner: üstüne yama yazılmaz, değişiklik geri alınır. */
async function kendiBozdugu(defter, kaset) {
  const k = defter.filter((x) => x.durum === "onarildi" && x.commit).sort((a, b) => b.degisti - a.degisti)[0];
  const degisen = k ? git("diff", "--name-only", `${k.commit}~1`, k.commit, "--", "video/telegram").cikti.split("\n").filter(Boolean) : [];
  if (!degisen.length || degisen.every((yol) => /\/ozellik_\w+\.js$/.test(yol))) return null; // yeni özelliğin hatası düzeltilir: Mert'in istediği şey bir hata yüzünden kaybolmasın
  const simdiki = dosyalariOku(`${DEPO}video/telegram`);
  const onceki = { ...simdiki, ...Object.fromEntries(degisen.map((yol) => [yol.split("/").pop(), `${git("show", `${k.commit}~1:${yol}`).cikti}\n`])) };
  const var_ = async (dosyalar) => { const s = await kopyada(dosyalar, (klasor) => oynat(klasor, kaset)); return Boolean(s.cokme) || s.hatalar.some((h) => ayniHata(h, kaset.hata)); };
  return (await var_(simdiki)) && !(await var_(onceki)) ? k : null;
}

/** GitHub, 60 gün değişmeyen depoda zamanlanmış işleri kapatır: 40 gündür değişiklik yoksa tarih yazılır. */
async function depoyuUyanikTut() {
  if (Date.now() / 1000 - Number(git("log", "-1", "--format=%ct").cikti) < 40 * 86400) return;
  writeFileSync(`${DEPO}tools/onarim/nabiz.txt`, `${new Date().toISOString()}\n`);
  git("add", "tools/onarim/nabiz.txt");
  git("commit", "-q", "-m", "Onarıcının nabzı");
  console.log((await gonder()) || "Depo 40 gündür değişmemişti, nabız yazıldı.");
}

const BASLIKLAR = { hata: (k) => `Bot kendi hatasını onardı: ${k.islev || "ekran"}, ${k.ad}`, yanlis: () => "Bot, yanlış gösterdiği söylenen ekranı düzeltti", istek: () => "Bota istenen özellik eklendi", fikir: () => "Bot kendini geliştirdi" };
/** Bir işi baştan sona bitirir. is: { imza, ad, istek?, kaset?, yeni?, kendi?, gece?, nedenler?, sessiz? }. Yapılamayan iş nedenleriyle deftere döner, gece başka yoldan denenir. */
async function isle(k, tur, calis) {
  const { sessiz } = k;
  await sonuc(k.imza, "deneniyor", { ...(k.yeni && { yeni: k.yeni }), sessiz });
  const testler = (yeni) => testEt(DEPO, yeni);
  let dolu = false; // günün yapay zekâ hakkı bittiyse iş yarına kalır
  const ozelDegil = Boolean(k.yeni || k.kendi), kendi = ozelDegil && !k.istendi; // istendi: Mert "yapamadıklarını yap" dedi, artık onun işidir
  // Daha güçlü ama hakkı az olan model: gece yeniden denenen işe ve Mert'in gördüğü işin son denemesine.
  const sor = async (mesajlar, { son, ...secenek } = {}) => { const y = await yapayZeka(mesajlar, { ...secenek, kendi, ...(!secenek.yargic && !secenek.uzun && (k.gece || (son && !kendi)) && { guclu: true }) }); dolu ||= Boolean(y.dolu); return y; };
  const s = await calis({ dosyalar: dosyalariOku(`${DEPO}video/telegram`), sor, testler, eski: k.nedenler || [], onarimlar: kendiOnarimlari(DEPO) });
  console.log(`${tur}: ${s.durum}, ${s.denemeler.length + (s.durum === "onarildi")} deneme`);
  const nedenler = s.denemeler.map((d) => String(d.neden).slice(0, 250));
  if (ozelDegil) for (const x of [s.not, ...nedenler]) console.log(`  ${x}`); // kendi bulduğu iş yalnız örnek kayıttan yazılır, özel bir şey taşımaz
  // Nedeni tek başına öğretmeye yetmiyor: yazdığı da okunur. Mert'in isteği ve şikâyeti herkese açık günlüğe hiç yazılmaz.
  if (kendi) s.denemeler.forEach((d, i) => console.log(`::group::${i + 1}. denemede yazdığı\n${String(d.yama).slice(0, 9000).replace(/^/gm, "| ")}\n::endgroup::`));
  if (s.durum === "ertele") return sonuc(k.imza, kendi || k.gece ? "birakildi" : "yeni", { not: "Yapay zekâ yanıt vermedi, yeniden deneyeceğim.", dolu, ...((kendi || k.gece) && { yine: "bekler" }) });
  if (s.duzelmis && (k.gece || sessiz)) return sonuc(k.imza, "duzelmis", { not: "Bu hata artık çıkmıyor." });
  if (s.durum !== "onarildi") return sonuc(k.imza, "birakildi", { not: s.not, nedenler, beceri: BECERI, sessiz, ...(s.yine && { yine: "denendi" }) });
  for (const [ad, kod] of Object.entries(s.yeni)) writeFileSync(`${DEPO}video/telegram/${ad}`, kod);
  for (const ad of s.silinen || []) rmSync(`${DEPO}video/telegram/${ad}`);
  git("add", "-A", "video/telegram");
  if (!git("commit", "-q", "-m", `${BASLIKLAR[tur](k)}\n\nTestlerden ve denemelerden geçti. Telegram'da /onarim ekranından geri alınır.`).ok) return sonuc(k.imza, "birakildi", { not: "Değişiklik kaydedilemedi." });
  const y = await yayinla();
  if (y.hata) return sonuc(k.imza, "birakildi", { not: `${y.hata}.`, beceri: BECERI, ...(!y.hata.startsWith("Canlıda") && { yine: "denendi" }) }); // araya başka iş girdiyse gece yenisinin üstüne yazılır
  return sonuc(k.imza, "onarildi", { not: s.not, commit: y.commit, ...(s.fark && { fark: s.fark }), ...(s.ekran && { ekran: s.ekran }), ...(s.sonra?.length && { sonra: s.sonra }) });
}

const durum = await uc("/onarim/durum").then((r) => (r.ok ? r.json() : null)).catch(() => null);
if (!(await botuUyandir())) process.exit(0);
if (!durum) {
  console.log("Defter okunamadı; bot henüz onarım uçlarını taşımıyor ya da ağ kesik.");
  process.exit(0);
}
console.log(durum.tetik ? "Bot onarıcıyı kendisi de başlatabiliyor." : "Botta GitHub anahtarı yok: onarıcı yalnız zamanlayıcıyla başlar.");
for (const x of durum.raporYazisi || []) console.log(x); // yalnız sayılar ve kusur türleri: Mert'in sözü buraya gelmez
await depoyuUyanikTut();
const { kapali, geri, uretiyor, zevk } = durum;
let { defter } = durum;
for (const x of elleBitenler(defter)) {
  if (await sonuc(x.imza, x.durum, { not: x.not })) console.log("Elle bitirilen bir iş defterde kapatıldı.");
  defter = defter.filter((k) => k.imza !== x.imza);
}
const simdi = Date.now();
const bugunku = defter.filter((k) => k.degisti > simdi - GUN && ["onarildi", "birakildi", "geri_alindi"].includes(k.durum)).length;
const sirada = (k) => k.durum === "yeni" || (k.durum === "deneniyor" && simdi - k.degisti > YARIM_MS);
const takildi = defter.filter((k) => sirada(k) && k.tur >= 3);
for (const k of takildi) await sonuc(k.imza, "birakildi", { not: "Üç kez başladım, bitiremedim." });
const is = defter.filter((k) => sirada(k) && !takildi.includes(k));
const hataMi = (k) => !["istek", "yanlis", "surum"].includes(k.ad);
// Yeni iş yokken, gece: yapamadıklarının sırası. Mert'in işi kendi bulduğundan öncedir.
const gece = is.length || new Date(simdi).getUTCHours() < GECE ? [] : defter.filter((k) => k.durum === "birakildi" && k.gece && simdi - k.degisti > GECE_ARASI).sort((a, b) => Boolean(a.kendi) - Boolean(b.kendi) || a.degisti - b.degisti).slice(0, 1);
const [hata, yanlis, istek] = [hataMi, (k) => k.ad === "yanlis", (k) => k.ad === "istek"].map((f) => is.find(f) || gece.find(f));
if (gece.length) console.log("Yapamadığım bir işi yeniden deniyorum.");
const eskiden = is.length || gece.length ? null : defter.find((k) => hataMi(k) && k.durum === "birakildi" && !k.gece && (k.beceri || 0) < BECERI && !/^Canlıda/.test(k.not || "")); // canlıda tutmayan onarım yeniden denenmez

if (uretiyor) console.log("Video üretiliyor, bot şimdi değiştirilmez.");
else if (geri) {
  const k = defter.find((x) => x.imza === geri);
  await (k ? geriAl(k) : sonuc(`s${simdi.toString(36)}`, "onarildi_kaldi", { yeni: { ad: "surum", yer: "Geri alınacak değişiklik defterden düşmüş" }, not: "Defterde yalnız son 20 iş durur." }));
}
else if (kapali) console.log("Kendini onarma kapalı.");
else if (bugunku >= GUNLUK_IS) console.log("Günlük iş sınırı doldu.");
else if (hata?.tara) {
  // Kendi aradığı hatanın kaseti saklanmaz, örnek kayıttan yeniden kurulur.
  const kaset = await yenidenBul(dosyalariOku(`${DEPO}video/telegram`), hata.tara);
  if (kaset) await isle(hata, "hata", (x) => hataOnar({ ...x, kaset, kendi: true }));
  else {
    console.log("Kendi bulduğum hata artık çıkmıyor, defterde kapattım.");
    await sonuc(hata.imza, "duzelmis", { not: "Bu hata artık çıkmıyor." });
  }
} else if (hata) {
  const r = await uc(`/onarim/kaset?imza=${hata.imza}`).catch(() => null);
  if (!r?.ok) console.log(r?.status === 404 ? "Hatanın ayrıntısı saklanamamış, yeniden kuramadım." : `Hatanın kaydı okunamadı (${r?.status || "ağ kesik"}), sonra yeniden bakacağım.`); // sessiz biten çalışmanın nedeni günlükten okunsun
  if (r?.status === 404) await sonuc(hata.imza, "birakildi", { not: "Hatanın ayrıntısı saklanamamış, yeniden kuramadım." });
  else if (r?.ok) {
    const kaset = await r.json();
    const suclu = await kendiBozdugu(defter, kaset);
    if (suclu && (await geriAl(suclu))) await sonuc(hata.imza, "onarildi", { not: "Buna kendi yaptığım değişiklik yol açmıştı, onu geri aldım." });
    else await isle(hata, "hata", (x) => hataOnar({ ...x, kaset }));
  }
} else if (yanlis) {
  const r = await uc(`/onarim/kaset?imza=${yanlis.imza}`).catch(() => null);
  const kaset = r?.ok ? await r.json() : ornekKaset({ dokun: yanlis.ekran }); // kaydı alınamayan ekranın yanlışı örnek kayıtla aranır
  await isle(yanlis, "yanlis", (x) => yanlisOnar({ ...x, kaset, istek: yanlis.istek }));
} else if (istek) await isle(istek, istek.kendi ? "fikir" : "istek", (x) => istekYap({ ...x, istek: istek.kendi ? istek.istek.replace(/<\/?[a-z]+>/gi, "") : istek.istek, parca: Boolean(istek.parca || istek.kendi), fikir: Boolean(istek.kendi) }));
else if (eskiden) {
  console.log(`Yeni öğrendiğimle, eskiden bıraktığım bir hataya yeniden bakıyorum${eskiden.tara && eskiden.yer ? `: ${eskiden.yer}` : "."}`); // yeri yalnız örnek kayıttan bulunanda yazılır, Mert'in dokunuşu günlüğe girmez
  const kaset = eskiden.tara ? await yenidenBul(dosyalariOku(`${DEPO}video/telegram`), eskiden.tara) : await uc(`/onarim/kaset?imza=${eskiden.imza}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  if (kaset) await isle({ ...eskiden, sessiz: true }, "hata", (x) => hataOnar({ ...x, kaset, yalnizHazir: true }));
  else await sonuc(eskiden.imza, eskiden.tara ? "duzelmis" : "birakildi", { not: "Bu hata artık çıkmıyor.", beceri: BECERI, sessiz: true });
} else {
  // Boş vakit: hata arama yapay zekâ harcamaz, her turda başka yerlere bakar. Fikir günde iki kez: senaryo yazımının hakkı yenmesin.
  const bulunan = await hataAra(dosyalariOku(`${DEPO}video/telegram`), Math.floor(simdi / 600000), defter.filter((k) => k.durum !== "duzelmis").map((k) => k.imza));
  console.log(bulunan ? `Kendi kodumda bir hata buldum: ${bulunan.yer}, ${bulunan.kaset.hata.ad}, ${bulunan.kaset.hata.islev || "ekran"}` : "Kendi kodumda yeni hata bulunmadı."); // örnek kayıttan: özel bir şey taşımaz
  const fikirAdi = `f${Math.floor(simdi / (GUN / 2))}`;
  if (bulunan) await isle({ imza: bulunan.imza, ad: bulunan.kaset.hata.ad, islev: bulunan.kaset.hata.islev, yeni: { ad: bulunan.kaset.hata.ad, yer: bulunan.yer, tara: bulunan.tara } }, "hata", (x) => hataOnar({ ...x, kaset: bulunan.kaset, kendi: true }));
  else if (!defter.some((k) => k.imza === fikirAdi)) {
    const gecmis = defter.filter((k) => k.ad === "istek" && k.kendi).map((k) => k.yer); // Mert'in istekleri karışmaz: fikir günlüğe yazılır
    // Günün ilk yarısında bir ekranını iyileştirir, ikinci yarısında kendine yeni bir özellik düşünür.
    const yeniOzellik = ortamda("FIKIR_TURU") ? ortamda("FIKIR_TURU") === "yeni" : new Date(simdi).getUTCHours() >= 12;
    const fikir = await fikirBul({ dosyalar: dosyalariOku(`${DEPO}video/telegram`), sor: (m, x) => yapayZeka(m, { ...x, kendi: true }), gecmis, zevk, yeniOzellik });
    console.log(`Fikrim: ${fikir || "yok"}`);
    if (fikir) await isle({ imza: fikirAdi, ad: "istek", yeni: { ad: "istek", yer: fikir, istek: fikir } }, "fikir", (x) => istekYap({ ...x, istek: fikir, parca: true, fikir: true })); // kendi fikri bölünmez
  } else if (durum.rapor && simdi - durum.rapor.alistirma.son > ALISTIRMA_ARASI) {
    // Kendi kendine konuşma alıştırması: sözler uydurmadır, günlüğe yazılabilir.
    const s = await alistirma({ dosyalar: dosyalariOku(`${DEPO}video/telegram`), sira: Math.floor(simdi / ALISTIRMA_ARASI), sor: yapayZeka, yaz: console.log });
    const b = await bilgiAlistirmasi({ sira: Math.floor(simdi / ALISTIRMA_ARASI), sor: yapayZeka, yaz: console.log });
    await uc("/onarim/ders", { ...s, n: s.n + b.n, dogru: s.dogru + b.dogru, bilgiler: b.bilgiler, yarim: s.yarim || b.yarim }).catch(() => console.log("Alıştırmanın sonucu bota yazılamadı."));
  }
}
