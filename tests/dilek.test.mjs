// Mert'in sohbet için kalıcı dilekleri: söz doğru okunur, yanıta uygulanır, benzeyen ama başka olan söz dilek sanılmaz.
import assert from "node:assert/strict";
import { test } from "node:test";
import { dilekle, dilekNotu, dilekOku, dilekSatirlari, dilekSozu, dilekUnut, ekle, istenmezKonu, konuAnar, konuDilegi } from "../video/telegram/dilek.js";

const oku = (s) => { const x = dilekOku(s); return x && [x.ne, x.deger]; };

test("dilek Mert'in söylediği gibi okunur", () => {
  for (const s of ["bana abi deme", "Abi deme bana", "bana bi daha abi deme", "bana hiç abi deme ya", "bana abi deme artık"]) assert.deepEqual(oku(s), ["demez", "abi"], s);
  assert.deepEqual(oku("bana koçum deme"), ["demez", "koçum"]);
  for (const s of ["bana patron de", "bundan sonra bana patron diye seslen", "bana sadece patron de"]) assert.deepEqual(oku(s), ["hitap", "patron"], s);
  for (const s of ["emoji kullanma", "mesajlarda emoji koyma", "bana emojisiz yaz", "emoji istemiyorum artık"]) assert.deepEqual(oku(s), ["emoji", false], s);
  for (const s of ["kısa yaz", "hep kısa yaz", "cevapları kısa tut", "bu kadar uzun yazma", "cevabı uzatma", "cevaplar kısa olsun", "kısa yaz bana", "mesajların çok uzun", "çok uzun yazıyosun"]) assert.deepEqual(oku(s), ["boy", "kisa"], s);
  assert.deepEqual(oku("artık detaylı anlat"), ["boy", "uzun"]);
  assert.deepEqual(oku("normal yaz"), ["boy", ""]);
  for (const s of ["dileklerimi göster", "neleri sevmediğimi biliyo musun"]) assert.equal(oku(s)?.[0], "liste", s);
});

test("videoyu, tek bir yanıtı ya da hikâyeyi anlatan söz dilek değildir", () => {
  for (const s of ["bana yalan deme", "bana öyle deme", "detaylı anlat", "uzun yaz", "videoya emoji koyma", "altyazıda emoji olmasın", "kısa olsun", "videolar kısa olsun", "kısa video yap", "başlığı kısa yaz", "senaryoyu kısa yaz",
    "kral de", "uzatma", "normal olsun", "çocuk dedesine bana abi deme dedi", "emoji nedir"]) assert.equal(dilekOku(s), null, s);
  for (const [s, deger] of [["daha samimi konuş", "samimi"], ["resmi konuşma", "samimi"], ["robot gibi konuşma", "samimi"], ["ciddi konuş", "ciddi"]]) assert.deepEqual(oku(s), ["ton", deger], s);
  for (const s of ["samimi bir video yap", "robot videosu yap", "videolar çok uzun", "altyazı çok uzun", "ciddi adam konuşuyor"]) assert.equal(dilekOku(s), null, s);
  assert.equal(dilekOku("kısa yaz").kalici, false); // az önce bir video konuşulduysa başlığını anlatıyor olabilir
});

test("karşıt dilek öncekini kaldırır", () => {
  const t = ekle(ekle({}, { ne: "demez", deger: "patron" }), { ne: "hitap", deger: "patron" });
  assert.deepEqual(t, { demez: [], hitap: "patron" });
  assert.deepEqual(ekle(t, { ne: "demez", deger: "patron" }), { demez: ["patron"], hitap: "" });
});

test("yanıtta hitap ve emoji düzelir, tırnak içi ve hikâyedeki kişi değişmez", () => {
  const t = { demez: ["abi", "kral"], emoji: false };
  assert.equal(dilekle("Abi, bakiyen 5,20 dolar. Pod kapalı abi.", t), "Bakiyen 5,20 dolar. Pod kapalı.");
  assert.equal(dilekle("✅ Oldu.\n🎬 Yeni video: “Abi, gel 🐻 diyen kral.”", t), "Oldu.\nYeni video: “Abi, gel diyen kral.”");
  assert.equal(dilekle("Hikâyedeki adam bir kral. Abisi onu arıyor.", t), "Hikâyedeki adam bir kral. Abisi onu arıyor.");
  assert.equal(dilekle("Kuyrukta 2 video var. İlki yarın çıkar.", { hitap: "patron" }), "Kuyrukta 2 video var patron. İlki yarın çıkar.");
  assert.equal(dilekle("Bakiye 5.20 dolar", { hitap: "patron" }), "Bakiye 5.20 dolar"); // noktalı sayı cümle sonu değildir
  assert.equal(dilekle("🎬 Aynı kalır abi.", {}), "🎬 Aynı kalır abi.");
  for (const s of ["Abi kardeşine sarılıyor.", "Kedi kaçar. Abi peşinden koşar.", "Evde iki kardeş ve bir abi."]) assert.equal(dilekle(s, t), s, s); // hikâyenin kişisi
  assert.equal(dilekle("Abi pod kapanıyor. Abi bakiyen azalıyor. Abi birazdan başlıyor.", t), "Pod kapanıyor. Bakiyen azalıyor. Birazdan başlıyor.");
});

test("yapay zekâya verilen not kısadır, dilek yoksa boştur", () => {
  assert.equal(dilekNotu({}), "");
  assert.match(dilekNotu({ demez: ["abi"], emoji: false, boy: "kisa" }), /ona "abi" deme; emoji kullanma; en çok 2 kısa cümle yaz\.$/);
  assert.match(dilekNotu({ ton: "samimi" }), /günlük konuş\.$/);
  assert.deepEqual(dilekSatirlari({ demez: ["Mert Bey"] }), [{ ad: 'Sana "Mert Bey" demem', no: "demez:Mert_Bey" }]);
});

test("uzun konu dileğinin düğmesi Telegram'ın 64 baytını geçmez ve yine doğru dileği siler", async () => {
  const uzun = ["muvaffakiyetsizleştiricileştirilmiş kahramanlaştırılamayanlar", "çekoslovakyalılaştırılamayan şövalyeleştirilemeyenler"], kv = { asistan_ders: { takilan: [], dersler: [], dilek: { demez: ["Mert Bey", "kardeşim"], konu: [...uzun, "kedi"] } } };
  const o = { env: { CHAT_MEMORY: { get: async (k) => kv[k] ?? null, put: async (k, v) => void (kv[k] = JSON.parse(v)) } }, a: { kvGet: async (e, k, v) => kv[k] ?? v } }, satirlar = dilekSatirlari(kv.asistan_ders.dilek);
  for (const x of satirlar) assert.ok(Buffer.byteLength(`/onarim dilek ${x.no}`) <= 64 && !/\s/.test(x.no), x.no);
  assert.deepEqual((await dilekUnut(o, satirlar.find((x) => x.ad.includes("muvaffak")).no)).dilek.konu, [uzun[1], "kedi"]);
});

test("konu dileği okunur; ayar, kusur, tarz ve üretim emri konu sanılmaz", () => {
  for (const [s, k] of [["bundan sonra hayvan videosu yapma", "hayvan"], ["videolarda kavga olmasın", "kavga"], ["bi daha köpek videosu yapma", "köpek"], ["kedili video yapma", "kedi"], ["uzaylı konulu video istemiyorum artık", "uzaylı"], ["yaşlı adam videosu yapma", "yaşlı adam"]])
    assert.equal(konuDilegi(s)?.deger, k, s);
  for (const s of ["yeni video yapma", "bugün video yapma", "kısa video yapma", "deneme videosu yapma", "korku videosu yapma", "hatalı video yapma", "videolarda bozuk el olmasın", "videolarda müzik olmasın", "pahalı video yapma", "kedi videosu yap", "kedi videosunu sil", "videoda kedi olmasın"])
    assert.equal(konuDilegi(s), null, s);
  assert.equal(konuDilegi("hayvan videosu yapabilirsin"), null); // istenmeyenlerde yoksa iş emri olabilir
  assert.equal(konuDilegi("hayvan videosu yapabilirsin", ["hayvan"]).kalksin, true);
});

test("istenmeyen konu ekleriyle ve türüyle tanınır, benzeyen söz tanınmaz", () => {
  for (const [konu, soz] of [["Kedi rafa tırmanır", "hayvan"], ["Köpeği kaybolan çocuk yola çıkar", "köpek"], ["İki komşu yumruk yumruğa gelir", "kavga"], ["Çocuk kitabını arar", "kitap"], ["Çoban köpeği eve döner", "kopek"]]) assert.ok(konuAnar(konu, soz), konu);
  for (const [konu, soz] of [["İtfaiyeci yaşlı kadını kurtarır", "kurt"], ["Kanat takan çocuk koşar", "kan"], ["Köylü köyünü onarır", "hayvan"], ["Kaleci topu kurtarır, kuleden atlar", "hayvan"], ["Balıkçı ağını toplar", "hayvan"]]) assert.ok(!konuAnar(konu, soz), konu);
});

test("konu dileği yalnız konuyu seçen kod onu okuyorsa kabul edilir, seçilen konuyu eler, geri alınır", async () => {
  const kv = new Map(), env = { CHAT_MEMORY: { get: async (k) => (kv.has(k) ? JSON.parse(kv.get(k)) : null), put: async (k, v) => void kv.set(k, v) } };
  const o = { env, a: { kvGet: async (e, k, v) => (await e.CHAT_MEMORY.get(k)) ?? v } }, hayir = () => false;
  assert.equal(await dilekSozu(o, "bundan sonra hayvan videosu yapma", hayir), ""); // tutulamayacak söz verilmez
  o.a.KONU_DILEGI = true;
  assert.match(await dilekSozu(o, "bundan sonra hayvan videosu yapma", hayir), /kendi seçtiğim konularda hayvan olmaz/);
  const istenmez = await istenmezKonu(env);
  assert.ok(istenmez("Kedi rafa tırmanır") && !istenmez("Balıkçı ağını toplar"));
  assert.equal(await istenmezKonu({ ...env, YETKI: {} }), null); // key'le giren başkasının videosuna karışmaz
  assert.match(await dilekSozu(o, "dileklerimi göster", hayir), /Kendi seçtiğim konuda hayvan olmaz/);
  assert.match(await dilekSozu(o, "hayvan videosu yapabilirsin", hayir), /yine olabilir/);
  assert.equal(await istenmezKonu(env), null);
  await dilekSozu(o, "videolarda kavga olmasın", hayir);
  assert.deepEqual((await dilekUnut(o, "konu:kavga")).dilek.konu, []);
});
