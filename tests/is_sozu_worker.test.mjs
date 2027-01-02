// Kısa iş sözleri: hangi video, vazgeçme, "düzeldi mi", ekrana ekleme. Benzeyen hikâye, soru ve başka iş buraya düşmez.
import assert from "node:assert/strict";
import { test } from "node:test";
import { altyaziNedeni, dahaIyi, duzelme, hangiVideo, isSozu, ONAY_BEKLER, raporIstegi } from "../video/telegram/is_sozu.js";

const SIMDI = Date.parse("2027-01-06T10:00:00Z"), SAAT = 3600000;
const kayit = (id, baslik, durum, once, ek = {}) => ({ id, baslik, durum, ts: SIMDI - once * SAAT, videoId: ["hata", "yuklenemedi"].includes(durum) ? "" : `yt${id}00000000`.slice(0, 11), ...ek });
// En yenisi üstte, canlıdaki gibi
const GECMIS = [kayit("v9", "Kayıp Köprü", "yayinda", 2), kayit("v8", "Işıklı Tünel", "onay", 8), kayit("v7", "Son Bilet", "yuklenemedi", 20), kayit("v6", "Yarım", "hata", 26), kayit("v5", "Eski Saatçi", "yayinda", 50)];
const d = (ek = {}) => ({ kuyruk: [], gecmis: GECMIS, taslaklar: [], plan: [], u: null, ...ek });
const bot = (text, once = 60000) => ({ role: "model", parts: [{ text }], yanit: SIMDI - once }), mert = (text) => ({ role: "user", parts: [{ text }], ts: SIMDI - 90000 });
const DUGME = [bot(`🔒 Gizliye alınacak\n${ONAY_BEKLER}`)], KUSUR = [mert("sesi kötü"), bot("(ekran açıldı: /kusur v8 ses)")], EKRAN = [bot("(ekran açıldı: /kusur ekran bi buton çalışmıyo)")];
const yt = (id) => GECMIS.find((k) => k.id === id).videoId;

test("son video en yenisidir: yapay zekâ listenin altındakini seçse de iş doğru videoya gider", () => {
  const sec = (is, soz, id, gecmis) => hangiVideo(d(), { is, id }, soz, gecmis, SIMDI);
  for (const [is, soz, id, beklenen, gecmis] of [
    ["sorun_bildir", "son videonun sesi kötü", "v5", "v9"], ["sorun_bildir", "en son videoda el bozuk", "v5", "v9"], ["gizle", "son videoyu gizle", yt("v5"), yt("v9")],
    ["yayinla", "son videoyu yayınla", yt("v9"), yt("v8")], // yayında olan yeniden yayınlanmaz, bekleyen en yenisi söyleniyor
    ["yeniden_uret", "aynı videoyu bi daha yap", "v5", "v9"], ["cizmeden_duzelt", "müzik çok yüksek", "v5", "v8", KUSUR], // az önce konuşulan
    ["cizmeden_duzelt", "müzik çok yüksek", "v5", "v9"],
    // Videoyu kendi sözüyle tarif ettiyse yapay zekânın seçtiği kalır
    ["gizle", "eski saatçi videosunu gizle", yt("v5"), yt("v5")], ["sorun_bildir", "dünkü videoda el bozuk", "v8", "v8"], ["yeniden_uret", "3 gün önceki videoyu tekrar yap", "v5", "v5"],
    ["kuyruk_sil", "son videoyu sil", "a1", "a1"], ["sorun_bildir", "sesi kötü", "a1", "a1"], ["sorun_bildir", "bir şey bozuk", "", ""],
  ]) assert.equal(sec(is, soz, id, gecmis), beklenen, `${is}: ${soz}`);
  // Son video söyleniyor ama iş onun değil: yapay zekânın seçtiği kalır
  for (const soz of ["son videodan önceki videoyu gizle", "son videoyu değil ondan öncekini gizle", "son video hariç hepsini gizle", "son videonun altındaki videoyu gizle", "son videonun altındakini gizle", "son video kalsın saatçi videosunu gizle", "son videoya dokunma tüneli gizle", "son videodaki gibi olmasın eski saatçi videosunu gizle"])
    assert.equal(sec("gizle", soz, yt("v5")), yt("v5"), soz);
  assert.equal(sec("yeniden_uret", "son video kalsın saatçi videosunu yeniden yap", "v5"), "v5");
  for (const [is, soz] of [["sorun_bildir", "son videonun altındaki yazı yanlış"], ["sorun_bildir", "son video eski gibi değil sesi kötü"], ["sorun_bildir", "son videodaki saat çok eski duruyor"]]) assert.equal(sec(is, soz, "v5"), "v9", soz);
  for (const soz of ["son videoyu gizle", "en son videoyu gizliye al", "son çıkan videoyu gizle"]) assert.equal(sec("gizle", soz, yt("v5")), yt("v9"), soz);
  assert.equal(sec("yayinla", "son çıkan videoyu herkese aç", yt("v5")), yt("v8"));
  const planli = d({ plan: [{ videoId: yt("v5"), ts: SIMDI + SAAT }] });
  assert.equal(hangiVideo(planli, { is: "zamanla", id: yt("v5"), deger: "iptal" }, "yayın saatini iptal et", [], SIMDI), yt("v5"));
});

test("vazgeçme sözü iş çalıştırmaz; içinde başka istek varsa kod karışmaz", () => {
  const yanit = (soz, gecmis = []) => isSozu(d(), soz, gecmis, SIMDI)?.yanit || "";
  for (const s of ["vazgeçtim silme", "boşver silme", "vaz geçtim gizleme"]) assert.match(yanit(s), /dokunmuyorum/, s);
  for (const s of ["vazgeçtim", "boşver", "yapma", "dur sakın başlatma", "istemiyorum kalsın", "gerek yok"]) assert.match(yanit(s, DUGME), /vazgeçtik/, s);
  for (const s of ["vazgeçtim", "yapma ya", "silme", "vazgeçtim kedi olsun", "vazgeçtim eski haline getir", "boşver onu, tilki yap"]) assert.equal(yanit(s), "", s);
  assert.equal(yanit("vazgeçtim kedi olsun", DUGME), "");
});

test("silme, ses kısma, yeniden yükleme ve ekran isteği tanınır; hikâye ve kuyruk sözü tanınmaz", () => {
  const coz = (soz, gecmis = []) => isSozu(d(), soz, gecmis, SIMDI);
  for (const s of ["son videoyu sil", "son videoyu siler misin", "yayındaki videoyu kaldır", "son videoyu youtube'dan sil"]) assert.equal(coz(s)?.sil?.id, "v9", s);
  assert.equal(coz("bu videoyu sil", KUSUR)?.sil?.id, "v8");
  assert.equal(isSozu(d({ gecmis: [kayit("v11", "Elle Silinen", "silindi", 1, { videoId: "ytv11000000" }), ...GECMIS] }), "son videoyu sil", [], SIMDI).sil.id, "v9"); // YouTube'dan elle silinmiş olan sayılmaz
  assert.equal(isSozu(d({ gecmis: [] }), "son videoyu sil", [], SIMDI).sil, null);
  const EKLENDI = [bot("🎬 Yeni video: Ormanda kaybolan çocuk")]; // az önce istenen video kuyrukta
  assert.equal(coz("son videoyu sil", EKLENDI), null);
  assert.equal(coz("yayındaki videoyu sil", EKLENDI)?.sil?.id, "v9");
  for (const s of ["sesi kıs", "müziği biraz kıs", "sesi kısar mısın"]) assert.deepEqual(coz(s, KUSUR)?.isler, [{ is: "cizmeden_duzelt", id: "v8", deger: "muzik_kisik" }], s);
  assert.deepEqual(coz("videoyu tekrar yükle").isler, [{ is: "yukle_tekrar" }]);
  for (const s of ["istatistik ekranını sadeleştir", "menüyü biraz kısalt", "kuyruk ekranına süre ekle", "ayarlar sayfasında toplam parayı göster", "ana menüye karne butonu ekle"]) assert.deepEqual(coz(s)?.isler, [{ is: "bota_ozellik", metin: s }], s);
  assert.equal(coz("kuyruk ekranındaki", EKRAN)?.ekran, "/kusur ekran bi buton çalışmıyo, kuyruk ekranındaki");
  for (const s of [
    "kuyruktaki videoyu sil", "bu videoyu sil", "son videoyu silmek istemiyorum", "son videoyu sildin mi", "kedi son videoyu siliyor", "sesi kıs", "radyonun sesini kıs diye bağıran dede", "adam sesini kısıyor", "birincinin müziğini kıs",
    "kuyruk ekranını göster", "kuyruk ekranını aç", "kuyruk ekranında ne yazıyor", "kuyruk ekranındaki", "telefon ekranına çatlak ekle", "2. sahnede bilgisayar ekranına yazı ekle", "uzay gemisinin paneline düğme koy", "videoda ekrana süre ekle",
  ]) assert.equal(coz(s), null, s);
  assert.equal(coz("kuyruğa yeni video ekle", EKRAN), null);
});

test("düzeldi mi sorusuna kayıt yanıt verir: başlamayan düzeltmeye evet denmez", async () => {
  const sor = (soz, gecmis, ek = {}, defter = []) => duzelme(d(ek), soz, gecmis, async () => defter, SIMDI);
  const baslamadi = await sor("düzeldi mi", KUSUR);
  assert.match(baslamadi.yanit, /^Hayır, "Işıklı Tünel" daha düzelmedi/);
  assert.deepEqual([baslamadi.ekran, baslamadi.kayit], ["/cizmeden v8", "v8"]);
  assert.match((await sor("ne zaman düzelecek", KUSUR)).yanit, /kendiliğinden düzelmez/);
  const is = { id: "k2", yeniden: { asil: "v8", eski: yt("v8") } };
  assert.match((await sor("düzeldi mi", KUSUR, { kuyruk: [{ id: "k1" }, is] })).yanit, /kuyrukta 2\. sırada/);
  assert.match((await sor("düzeldi mi", KUSUR, { kuyruk: [is], u: { id: "k2" } })).yanit, /Şu an düzeltiliyor/);
  assert.match((await sor("düzeldi mi", KUSUR, { gecmis: [kayit("v10", "Işıklı Tünel 2", "onay", 1, { yeniden: { asil: "v8" } }), ...GECMIS] })).yanit, /Düzeltilmiş hâli çıktı: "Işıklı Tünel 2"/);
  assert.match((await sor("düzeldi mi", EKRAN, {}, [{ ad: "istek", hal: "✅ eklendi" }, { ad: "yanlis", hal: "⏳ sırada" }])).yanit, /⏳ sırada/);
  for (const s of ["hava düzeldi mi", "internet düzeldi mi", "düzeldi mi", "kendini düzelttin mi", "ilişkileri düzeldi mi dedenin"]) assert.equal(await sor(s, []), null, s);
});

test("altyazının neden olmadığı kayıttan söylenir", async () => {
  const sor = (soz, is) => altyaziNedeni(d(), soz, async (ad) => (ad === "is_yedek:v9" ? is : null), [], SIMDI);
  assert.match((await sor("altyazı yok niye", { altyazi: "yok", seslendirmeler: ["a"] })).yanit, /altyazısız ayarıyla/);
  assert.match((await sor("son videoda altyazı yok", { altyazi: "oto", seslendirmeler: ["a"] })).yanit, /açıktı, çıkması gerekiyordu/);
  assert.match((await sor("altyazı niye çıkmamış", { altyazi: "oto", seslendirmeler: ["", ""] })).yanit, /konuşma yok/);
  assert.match((await sor("altyazı yok niye", null)).yanit, /kayıtlı değil/);
  for (const s of ["altyazıyı kaldır", "altyazı stili ne", "altyazı yok olsun", "altyazı niye kayık"]) assert.equal(await sor(s, {}), null, s);
});

test("daha iyi olsun sözü senariste açık istek olur; içinde ne istediği varsa olduğu gibi kalır", () => {
  for (const s of ["aynı videoyu bi daha yap ama daha iyi", "daha iyi olsun", "bu videoyu yeniden yap daha güzel olsun"]) assert.match(dahaIyi(s), /aynı kalsın/, s);
  for (const s of ["aynı videoyu bi daha yap", "sonu daha iyi olsun", "daha iyi bir kedi olsun", "daha iyi bir dünya için savaşan çocuk", "daha kaliteli olsun"]) assert.equal(dahaIyi(s), "", s);
});

test("her gün yazması istenen sayı günlük raporda varsa bunu söyler, kapalıysa ya da başka saat istenirse raporu kurar", async () => {
  const sor = (soz, saat = 21) => raporIstegi(soz, async () => saat);
  for (const s of ["bana hergün abone sayısını yaz", "her gün izlenmeyi yaz", "her gece kaç video çıktığını yaz"]) assert.match((await sor(s)).yanit, /zaten her gün 21:00 raporunda/, s);
  for (const [s, saat, deger] of [["bana hergün abone sayısını yaz", null, "9"], ["her sabah bakiyeyi yaz", 21, "9"], ["akşamları bana özet at", 21, "18"], ["her gün saat 12 de abone sayısını gönder", 21, "12"], ["günlük raporu akşam 9 da at", 9, "21"], ["raporu sabah gönder", 21, "9"], ["raporu akşam 6 da at", 21, "18"]]) assert.deepEqual((await sor(s, saat)).isler, [{ is: "ayar", id: "gunluk_rapor", deger }], s);
  assert.match((await sor("her akşam 7 de bakiyeyi yaz")).not, /18:00 saatinde gelecek.*en yakını/);
  for (const s of ["her gün 3 video yap", "her gün komşusuna para veren adam", "her sabah gazete yazan dede", "her gün izlenme neden düşüyor", "abone sayısını yaz", "her gün rapor yazma", "her gün hava durumunu yaz", "raporu yarın sabah patrona götüren kız"]) assert.equal(await sor(s), null, s);
});

test("'iptal et', 'dur': süren iş kayıttan bulunur, kesen iş düğmesini bekler", () => {
  const is = (soz, ek, gecmis = []) => { const r = isSozu(d(ek), soz, gecmis, SIMDI); return r && (r.yanit || r.isler.map((v) => `${v.is} ${v.id}`).join()); };
  const suren = { u: { id: "u1", baslik: "Ada" }, h: { uretim: [{ id: "p1" }] } }, yazilan = { taslaklar: [{ v: { kimlik: "k7", konu: "Ayı" }, yaziliyor: true }] }, kuyruk = { kuyruk: [{ id: "a1" }, { id: "a2" }] };
  for (const s of ["iptal et", "dur", "videoyu durdur", "tamam iptal", "durdur hemen"]) {
    assert.equal(is(s, suren), "pod_kapat p1", s);
    assert.equal(is(s, { ...suren, ...yazilan }), "kuyruk_sil k7", s); // az önce istenen, hâlâ yazılan
    assert.match(is(s), /süren bir iş yok/, s);
  }
  assert.equal(is("vazgeçtim", yazilan), "kuyruk_sil k7");
  assert.equal(is("vazgeçtim", suren, [bot("Yatay mı olsun, dikey mi?")]), "Tamam, vazgeçtik."); // üretimi durdurmak için "durdur" demesi gerekir
  assert.equal(is("iptal et", kuyruk, [bot('🎬 Yeni video: "Ada"\nKuyruğa eklendi')]), "kuyruk_sil a2");
  for (const s of ["iptal etme", "yayını iptal et", "dur bi dakika", "otopilotu durdur", "duran saati çalıştıran çocuk", "iptal edilen uçuş", "durdurulamaz robot"]) assert.equal(is(s, suren), null, s);
});

test("'tekrar dene' en son olmayan işi, 'aynısını yap' konuşulan ya da son biten videoyu anlatır", () => {
  const olan = (soz, gecmis = [], kayitlar = GECMIS) => { const r = isSozu(d({ gecmis: kayitlar }), soz, gecmis, SIMDI); return r?.isler ? r.isler.map((x) => `${x.is}:${x.id}`).join() : r ? "baska" : ""; };
  const hatali = [kayit("h1", "Kırık Ayna", "hata", 1), ...GECMIS], yuklenmeyen = [kayit("u1", "Uzun Yol", "yuklenemedi", 1), ...GECMIS];
  for (const soz of ["tekrar dene", "bi daha dene hadi", "yine dene", "tamam yeniden denesene"]) {
    assert.equal(olan(soz, [], hatali), "yeniden_uret:h1", soz);
    assert.equal(olan(soz, [], yuklenmeyen), "yukle_tekrar:u1", soz); // pod açan iş düğmesini bekler
    assert.equal(olan(soz), "", soz); // son video sorunsuz: neyin deneneceği kayıtta yok
  }
  assert.equal(olan("tekrar dene", [], [kayit("h1", "Kırık Ayna", "hata", 30), ...GECMIS]), "", "dünden önceki hata");
  assert.equal(olan("tekrar dene", [bot("🔧 Yeni videolarda müzik: yok")], hatali), "", "başka bir şey konuşuluyor");
  assert.equal(olan("tekrar dene", [bot('"Kırık Ayna" üretilemedi.')], hatali), "yeniden_uret:h1");
  for (const soz of ["aynısını yap", "aynısından bi tane daha yap", "aynı videoyu bi daha yap", "son videoyu baştan üret", "son videoyu tekrar yap"]) assert.equal(olan(soz), "yeniden_uret:v9", soz);
  const konusuldu = [bot('"Eski Saatçi" 1200 izlendi.')];
  for (const soz of ["aynısını yap", "bunu bi daha yap", "o videoyu tekrar çek"]) assert.equal(olan(soz, konusuldu), "yeniden_uret:v5", soz);
  for (const soz of ["bunu bi daha yap", "son videoyu yap", "aynı videoyu yapma", "aynısı olmuş", "son videoyu izledin mi", "aynısını yap ama kışın geçsin", "bi daha yapma", "bi daha dene dedi usta çırağına", "aynısını yapan bir robot"]) assert.equal(olan(soz), "", soz);
  assert.equal(olan("aynısını yap", [bot("🔧 Yeni videolarda müzik: yok")]), "", "az önce video konuşulmadı");
});
