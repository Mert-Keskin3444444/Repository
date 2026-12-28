// Konuşmalı video (konusma.js) testleri: gerçek fetch() girişi, sahte Telegram ve yapay zekâ.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import {
  diyalogKusurlari, konusanAdi, konusanKusurlari, konusanMetin, SESLER, sesleriSabitle, sesSec, sozMetni, sozuTemizle, TURLER, yasi,
} from "../video/telegram/konusma.js";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const ANAHTAR = createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex");

const KAHRAMAN = "A young waitress in her early twenties with a slim build, long dark brown hair tied back, hazel eyes and freckles, wearing a white cotton blouse with a round collar, a knee-length teal apron and brown leather shoes";
const IKINCI = { ad: "the old woman", tarif: "a woman in her seventies with short silver hair, deep wrinkles, a high-necked burgundy velvet dress and pearl earrings" };
const SOZLER = [
  ["kahraman", "Bu yüzük annemle gömüldü, sizin parmağınızda ne işi var?"],
  ["ikinci", "Çek elini! İkizini kızımın parmağına ben taktım, ben!"],
  ["kahraman", "Kızınız mı? Annem ölürken bana kimsemiz yok demişti!"],
  ["ikinci", "Kimsesi vardı, yirmi yıl kapısında bekledim, açmadı!"],
  ["kahraman", "O mektupları siz mi yazdınız? Hepsini ben yaktım..."],
  ["ikinci", "Yaktıysan sonuncuyu da okumadın, o hâlâ yaşıyor kızım!"],
];
const hikaye = (n, ek = {}) => ({
  tarz: "sinematik",
  kurgu: { kahraman: "genç garson kız ve yaşlı kadın", amac: "Yüzüğün nereden geldiğini öğrenmek", engel: "Kadın her soruda sertleşiyor", final_adaylari: ["a", "b", "c"], final: "Aslında annesi hâlâ yaşıyor", ipucu: "Kızın boynundaki mavi taş", yanilgi: "Kadın hırsız sanılır", soru: "Yüzük nereden geldi?", bedel: "Kadın giderse cevap da gider", donus: "Kadın ikiz yüzüğü anlatır" },
  acilis_adaylari: ["Annemin yüzüğünü mezardan siz mi çıkardınız, söyleyin bana?"],
  anlatici: "huzun", baslik: "Annesiyle gömülen yüzük bu kadının parmağında", kapak: "MEZARDAKİ YÜZÜK",
  aciklama: "Genç garson, yaşlı müşterinin parmağında annesiyle gömülen yüzüğü görür. Sizce kadın doğruyu mu söylüyor?",
  hashtagler: ["#dizi", "#dram"], ilk_yorum: "Yüzüğü parmağında gördüğü an siz olsanız ne yapardınız?",
  sahneler: SOZLER.slice(0, n).map(([konusan, seslendirme], i) => ({ olay: `Garson ile yaşlı kadın masanın iki yanında ${i + 1}. kez yüzleşir.`, konusan, seslendirme })),
  ...ek,
});
const goruntu = (sahneler) => ({
  karakter: KAHRAMAN, ikinci: IKINCI,
  dunya: "Interior of a small old restaurant at night, dark walnut tables and brass lamps, a tall window with rain running down the glass lies on the left, a long marble counter stands on the right, warm amber and deep green palette",
  nesne: { ad: "the ring", tarif: "a thin worn gold ring with one oval blue stone and tiny scratches on its band" },
  sahneler: sahneler.map((x, i) => ({
    yer: "",
    prompt: x.konusan === "ikinci"
      ? `The old woman pulls her wrist free and speaks, her shoulders rising with take ${i}, one hand covering her mouth. Her chin trembles and her eyes harden, fixed on the waitress. The brass lamp lights her from the side. Wide full-body shot, 35mm lens, slow push-in.`
      : `She leans across the table toward the old woman and speaks, her fingers closing around the ring for the ${i + 1} time. Her brows pull together and her eyes fill, fixed on the old woman. The brass lamp lights her from the side. Medium shot, slow dolly.`,
  })),
});

function kur({ kv = {}, hikayesi = hikaye, planEk = {}, sozler, gorsel = goruntu } = {}) {
  const store = new Map(Object.entries({ wiz_sure: "30", ...kv }));
  const kayit = { tg: [], ai: [] };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", GROQ_API_KEY: "G",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null;
    const j = (x) => new Response(JSON.stringify(x));
    if (String(url).includes("api.telegram.org")) { kayit.tg.push(govde); return j({ ok: true, result: { message_id: 900 } }); }
    if (!String(url).includes("groq.com")) throw new Error("beklenmeyen istek: " + url);
    const [sistem, metin] = govde.messages.map((m) => m.content);
    kayit.ai.push({ sistem, metin, pay: govde.max_tokens });
    const n = Number(metin.match(/tam (\d+) sahne/)?.[1] || 6);
    const yanit = /^İzleyicinin yön/.test(sistem)
      ? /Sorulan yollar/.test(metin)
        ? { fikir: "Garson yüzüğün içindeki tarihi okurken lokantanın kapısı içeriden kilitlenir ve ışıklar söner", a: "kapıyı kırsın", b: "ışığı yaksın" }
        : { fikir: "Genç garson, yaşlı müşterinin parmağındaki yüzüğü alıp kaçmakla ona inanmak arasında kalır", a: "yüzüğü alsın", b: "ona inansın", tarz: "sinematik" }
      : /planla\.\n/.test(metin) ? { fikir: "Genç garson, yaşlı müşterinin parmağında annesiyle birlikte gömülen mavi taşlı yüzüğü görür ve ondan hesap sorar", ad: "Mavi Taş", tarz: "sinematik", vakit: "gece", gecis: "hemen ardından, aynı lokantada", ...planEk }
      : /senaristisin/.test(sistem) ? hikayesi(n)
      : /görüntü yönetmenisin/.test(sistem) ? gorsel(hikayesi(n).sahneler)
      : sozler && /diyalog yazarısın/.test(sistem) ? { baslik: hikayesi(n).baslik, seslendirmeler: sozler }
      : undefined;
    return j({ choices: [{ message: { content: yanit === undefined ? "bozuk{" : JSON.stringify(yanit) } }] });
  };
  const yolla = async (data) => {
    const bekle = [];
    const istek = new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": ANAHTAR }, body: JSON.stringify({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 5, chat: { id: 42 } } } }) });
    await worker.fetch(istek, env, { waitUntil: (p) => bekle.push(p) });
    while (bekle.length) await bekle.shift();
  };
  const oku = (k) => JSON.parse(store.get(k) || "null");
  return { store, kayit, yolla, oku };
}

test("/konusma <tür>: kişiler kendi sesiyle konuşur, işte kimin konuştuğu ve sesi yazar", async () => {
  const { kayit, yolla, oku } = kur();
  await yolla("/konusma aile");
  const [is] = oku("uret_kuyruk");
  assert.deepEqual(is.konusanlar.map((k) => k.kim), ["kahraman", "ikinci", "kahraman", "ikinci", "kahraman", "ikinci"]);
  const [kiz, kadin] = is.konusanlar;
  assert.match(kiz.ses, /^kadin_genc/);
  assert.match(kadin.ses, /^kadin_(?:yasli|olgun)/);
  assert.equal(kadin.ad, "the old woman");
  assert.deepEqual(is.seslendirmeler, SOZLER.map(([, x]) => x));
  assert.deepEqual(is.kusurlar, []);
  assert.equal(is.ara_cekimler, undefined); // konuşan yüzün üstüne yakın plan kesilmez
  assert.equal(is.dizi.ad, "Mavi Taş");
  assert.match(kayit.ai[0].metin, /Dizinin türü Aile Sırrı/);
  assert.match(kayit.ai[0].metin, /ilk bölümde yalnız ucu görünsün/);
  assert.match(kayit.ai[1].metin, /KONUŞMALI VİDEO/);
  assert.ok(!kayit.ai.some((x) => x.metin.includes('"basamaklar"'))); // tek anlatıcının söz sırası konuşmaya uygulanmaz
  assert.match(kayit.tg.at(-1).text, /🎭 Konuşmalar\n🔵 Bu yüzük annemle gömüldü.*\n🟠 Çek elini!/);
});

test("konuşan sahnenin karesinde yalnız konuşanın yüzü görünür, ağzı açıktadır, model geniş çekim yazsa da kadraj değişmez", async () => {
  const { yolla, oku } = kur();
  await yolla("/konusma aile");
  const [is] = oku("uret_kuyruk");
  is.sahne_promptlari.forEach((x, i) => {
    assert.ok(x.length <= 1600 && x.startsWith(KAHRAMAN), `${i}: ${x.length}`);
    assert.match(x, /Second character: the old woman, a woman in her seventies/);
    assert.match(x, /\bspeaks\b/);
    assert.doesNotMatch(x, /covering her mouth|full-body|Medium shot|dolly|push-in/);
  });
  assert.match(is.sahne_promptlari[0], /over the old woman's blurred shoulder, the waitress's face three-quarters to the right, her whole mouth visible/);
  assert.match(is.sahne_promptlari[1], /The old woman pulls her wrist free and speaks.*over the waitress's blurred shoulder, the old woman's face three-quarters to the left/);
});

test("dizinin sonraki bölümü konuşmalı sürer, herkes aynı sesle konuşur", async () => {
  const { store, kayit, yolla, oku } = kur();
  await yolla("/konusma intikam");
  const [d] = oku("diziler");
  assert.equal(d.konusma, "acik");
  assert.equal(d.tur, "intikam");
  const ilk = oku("uret_kuyruk")[0].konusanlar;
  assert.deepEqual(d.sesler, { kahraman: ilk[0].ses, "the old woman": ilk[1].ses });
  // Ses, tariften yeniden seçilse başka çıkacak olsa da kayıttaki kalır.
  d.sesler["the old woman"] = "kadin_olgun2";
  store.set("diziler", JSON.stringify([d]));
  kayit.ai.length = 0;
  await yolla(`/dizi_bolum ${d.id}`);
  const ikinci = oku("uret_kuyruk")[1];
  assert.equal(ikinci.dizi.bolum, 2);
  assert.deepEqual([...new Set(ikinci.konusanlar.map((k) => k.ses))], [ilk[0].ses, "kadin_olgun2"]);
  assert.match(kayit.ai[0].metin, /öncekinin merakta bıraktığı anın devamıdır/);
});

test("Yeniden Yaz konuşmalı işi konuşmalı, anlatıcılı işi anlatıcılı bırakır", async () => {
  const { kayit, yolla, oku, store } = kur();
  await yolla("/konusma aile");
  const [is] = oku("uret_kuyruk");
  kayit.ai.length = 0;
  await yolla(`/uret_yenile ${is.id}`);
  assert.match(kayit.ai[0].metin, /KONUŞMALI VİDEO/);
  assert.equal(oku("uret_kuyruk")[0].konusanlar.length, 6);
  const { konusanlar, dizi, ...eski } = oku("uret_kuyruk")[0];
  store.set("uret_kuyruk", JSON.stringify([eski]));
  store.set("wiz_konusma", "acik");
  kayit.ai.length = 0;
  await yolla(`/uret_yenile ${is.id}`);
  assert.doesNotMatch(kayit.ai[0].metin, /KONUŞMALI VİDEO/);
});

test("ayar açılınca sihirbazdaki videoda da kişiler konuşur; doğa belgeselini yine anlatıcı okur", async () => {
  const { kayit, yolla, store } = kur({ kv: { "wiz:k1": JSON.stringify({ tarz: "sinematik", fikir: "Genç garson, yaşlı müşteriden yüzüğün hesabını sorar" }), "wiz:k2": JSON.stringify({ tarz: "doga", fikir: "Yavru penguen fırtınada kolonisini arar" }) } });
  await yolla("/konusma ac");
  assert.equal(store.get("wiz_konusma"), "acik");
  await yolla("/uret_sec k1");
  assert.match(kayit.ai.find((x) => /senaristisin/.test(x.sistem)).metin, /KONUŞMALI VİDEO/);
  kayit.ai.length = 0;
  await yolla("/uret_sec k2");
  assert.doesNotMatch(kayit.ai.find((x) => /senaristisin/.test(x.sistem)).metin, /KONUŞMALI VİDEO/);
  await yolla("/konusma kapat");
  assert.equal(store.get("wiz_konusma"), "kapali");
});

test("kahraman hayvansa sözleri anlatıcı okur, işte konuşan yazmaz", async () => {
  const tilki = (n) => ({ ...hikaye(n), sahneler: hikaye(n).sahneler.map((x) => ({ ...x, konusan: "anlatici" })) });
  const { yolla, oku } = kur({ hikayesi: tilki });
  await yolla("/konusma fantastik");
  assert.equal(oku("uret_kuyruk")?.[0]?.konusanlar, undefined);
});

test("karşısındaki hayvan ya da robotsa onun sözünü de anlatıcı okur, insan yetişkinse kendi sesiyle konuşur", async () => {
  const konusanlar = async (ikinci) => {
    const { yolla, oku } = kur({ gorsel: (x) => ({ ...goruntu(x), ikinci }) });
    await yolla("/konusma aile");
    return oku("uret_kuyruk")[0].konusanlar.map((k) => k?.kim || "anlatici");
  };
  const susan = ["kahraman", "anlatici", "kahraman", "anlatici", "kahraman", "anlatici"];
  assert.deepEqual(await konusanlar({ ad: "the kitten", tarif: "a tiny grey tabby kitten with round green eyes and one white front paw" }), susan);
  assert.deepEqual(await konusanlar({ ad: "the robot", tarif: "a tall steel robot with round glass eyes and a dented chest plate" }), susan);
  assert.deepEqual(await konusanlar({ ad: "the dog trainer", tarif: "a stocky man in his fifties with a grey beard, a green waxed jacket and brown boots" }), ["kahraman", "ikinci", "kahraman", "ikinci", "kahraman", "ikinci"]);
});

test("tür ekranı on türü, genel açma düğmesini ve geri yolunu gösterir", async () => {
  const { kayit, yolla } = kur();
  await yolla("/konusma");
  const dugmeler = kayit.tg.at(-1).reply_markup.inline_keyboard.flat().map((x) => x.callback_data);
  for (const k of Object.keys(TURLER)) assert.ok(dugmeler.includes(`/konusma ${k}`), k);
  assert.ok(["/konusma sen", "/konusma ac", "/dizi", "/kat_video"].every((x) => dugmeler.includes(x)));
  assert.ok(dugmeler.every((x) => Buffer.byteLength(x) <= 64));
});

test("AI isteği + yanıt payı konuşmalı videoda da Groq'un dakikalık 8000 token sınırını aşmaz", async () => {
  const { kayit, yolla } = kur({ kv: { wiz_konusma: "acik", "wiz:k1": JSON.stringify({ tarz: "sinematik", fikir: "uzun bir konu anlatımı ".repeat(65) }) } });
  await yolla("/uret_sec k1");
  assert.ok(kayit.ai.length > 2);
  for (const x of kayit.ai) assert.ok((x.sistem.length + x.metin.length) / 2.9 + x.pay <= 7901, `${x.sistem.slice(0, 40)}: ${x.sistem.length + x.metin.length} ${x.pay}`);
});

test("ses, tarifteki yaşa ve cinsiyete göre seçilir; aynı videoda iki kişi aynı sesi almaz", () => {
  for (const [tarif, beklenen] of [
    ["A stocky fisherman in his fifties with a grey beard", /^erkek_olgun/],
    ["An elderly woman with white hair", /^kadin_yasli/],
    ["A 9-year-old girl with red braids, her father's scarf around her neck", /^cocuk_kiz/],
    ["A teenage boy, 16 years old, in a school uniform", /^erkek_genc/],
    ["the old man, a stooped man with silver hair and a brown wool coat", /^erkek_yasli/],
    ["A woman in her forties beside her husband", /^kadin_olgun/],
    ["A young man in a grey suit", /^erkek_genc/],
  ]) assert.match(sesSec(tarif), beklenen, tarif);
  assert.equal(yasi("A nineteen-year-old student"), 17);
  assert.equal(yasi("A man aged 63"), 63);
  for (const ses of SESLER) assert.ok(SESLER.includes(sesSec("An elderly man", ses)));
  for (const t of ["An elderly man", "A 9-year-old girl", "A young woman", "A man in his forties"]) assert.notEqual(sesSec(t, sesSec(t)), sesSec(t), t);
  const sabit = sesleriSabitle([{ kim: "ikinci", ses: "erkek_olgun1", ad: "the lawyer" }, null], { kahraman: "erkek_olgun1" });
  assert.equal(sabit[0].ses, "erkek_olgun2");
  assert.equal(sabit[1], null);
});

test("bütün seslerin kaydı ve yazısı pod tarafında durur", () => {
  const py = readFileSync(new URL("../video/otonom_konusma.py", import.meta.url), "utf8");
  for (const s of SESLER) assert.match(py, new RegExp(`"${s}":`), s);
});

test("diyalog denetimi: devrik söz ve eksiz soru kusur değildir, anlatıcı cümlesi kusurdur", () => {
  const kusurlar = [["fiilsiz veya devrik biten cümle", 1], ["soru olmayan cümlede soru işareti", 1], ["kısa seslendirme", 2]];
  assert.deepEqual(diyalogKusurlari(kusurlar, ["Çek elini hemen!"]), [["kısa seslendirme", 2]]);
  assert.match(diyalogKusurlari([], ["Gitme, dedi Elif."])[0][0], /anlatıcı gibi/);
  assert.deepEqual(konusanKusurlari([{ konusan: "ikinci" }], null), ["konuşacak insan yok, sözleri anlatıcı okuyacak"]);
  assert.match(konusanKusurlari([{ konusan: "kahraman" }, { konusan: "ikinci" }], [{ kim: "kahraman" }, null])[0], /ikinci alanında tarifi yok/);
  assert.match(konusanKusurlari(Array(3).fill({ konusan: "kahraman" }), Array(3).fill({ kim: "kahraman" }))[0], /hep aynı kişi/);
});

test("söz ve konuşan alanı temizlenir", () => {
  assert.equal(sozuTemizle('Elif: "Gitme!"'), "Gitme!");
  assert.equal(sozuTemizle("Kahraman: Dur (bağırarak) gitme!"), "Dur gitme!");
  assert.equal(sozuTemizle("Saat üç: ya şimdi ya hiç!"), "Saat üç: ya şimdi ya hiç!");
  assert.equal(sozuTemizle('(kahraman söylüyor): "Kızınız mı?"'), "Kızınız mı?");
  assert.equal(sozuTemizle("Yaşlı kadın: Çek elini!"), "Çek elini!");
  assert.deepEqual(["Kahraman", "ikinci kişi", "Anlatıcı", "narrator", "Elif", undefined].map(konusanAdi), ["kahraman", "ikinci", "anlatici", "anlatici", "", ""]);
  assert.equal(sozMetni({ seslendirmeler: ["a", "b"] }), "a b");
  assert.equal(sozMetni({ seslendirmeler: ["a", "b"], konusanlar: [{ kim: "ikinci" }, null] }), "🟠 a\n🎙 b");
});

test("yüz ifadesindeki çene ve dudak eli attırmaz, konuşan cümle öznesiz kalmaz", () => {
  const cumlele = (m) => m.split(/(?<=[.!?])\s+(?=[A-Z])/);
  const yaz = (x) => konusanMetin(x, { kim: "kahraman", konusan: "the man", dinleyen: "the guard", iyelik: "his", cumlele, cekimMi: () => false }).replace(/ Chest-up.*/, "");
  for (const x of [
    "His hands grip the table edge as his jaw tightens and he speaks to the guard. His brows pull together.",
    "He speaks to the guard, his fingers closing around the ring while his jaw clenches. His eyes narrow.",
    "He grabs the collar of his coat and lifts his chin, speaking to the guard. His eyes narrow.",
    "He leans toward the guard and speaks, one hand flat on the table. His fingers tremble as his lips part, his eyes wet.",
  ]) assert.equal(yaz(x), x);
  assert.equal(yaz("He speaks to the guard. One hand covers his mouth, his eyes wet."), "He speaks to the guard. His eyes wet.");
  assert.equal(yaz("His fist pressed to his lips. His eyes narrow."), "The man speaks to the guard. His eyes narrow.");
});

test("konuşmalı ayar doğa tarzının konusunu değiştirmez; dizi ve etkileşimli seri nasıl başladıysa öyle sürer", async () => {
  const dogada = kur({ kv: { wiz_konusma: "acik" } });
  await dogada.yolla("/uret_tarz doga");
  assert.ok(dogada.kayit.ai.length && !dogada.kayit.ai.some((x) => /KONUŞMALI olacak/.test(x.metin)));
  for (const [ilk, sonra] of [["kapali", "acik"], ["acik", "kapali"]]) {
    const { store, yolla, oku } = kur({ kv: { wiz_konusma: ilk } });
    await yolla("/dizi_yeni");
    store.set("wiz_konusma", sonra);
    await yolla(`/dizi_bolum ${oku("diziler")[0].id}`);
    const kuyruk = oku("uret_kuyruk");
    assert.equal(kuyruk.length, 2);
    for (const is of kuyruk) assert.equal(Boolean(is.konusanlar), ilk === "acik", `${ilk} → ${sonra}`);
  }
});

test("etkileşimli dizide herkesin sesi bölümden bölüme aynı kalır, yol sorusunu anlatıcı okur", async () => {
  const { store, yolla, oku } = kur({ kv: { wiz_konusma: "acik" } });
  await yolla("/secim");
  const kuyruk = oku("uret_kuyruk");
  assert.equal(kuyruk[0].konusanlar.at(-1), null);
  // Tarif bir kelime değişince seçilecek ses de değişebilir: ilk bölümde duyulan ses geçerlidir
  const duyulan = { kahraman: "erkek_genc2", ikinci: "kadin_olgun2" };
  store.set("uret_kuyruk", JSON.stringify([{ ...kuyruk[0], konusanlar: kuyruk[0].konusanlar.map((k) => k && { ...k, ses: duyulan[k.kim] }) }]));
  await yolla(`/secim_devam ${kuyruk[0].id} a`);
  const is = oku("uret_kuyruk").at(-1);
  assert.equal(is.secim.bolum, 2);
  assert.deepEqual(is.konusanlar.filter(Boolean).map((k) => k.ses), is.konusanlar.filter(Boolean).map((k) => duyulan[k.kim]));
  await yolla(`/uret_yenile ${is.id}`);
  assert.deepEqual(oku("uret_kuyruk").at(-1).konusanlar, is.konusanlar);
});

test("Rastgele, hazır senaryoyu yalnız aynı konuşma ayarında yazılmışsa verir", async () => {
  const hazir = (imza, fikir, i) => ({ ts: Date.now() - i * 1000, kod: "x", imza, karar: { fikir, tarz: "sinematik", sure: 30, yayin: "short" }, paket: { kusurlar: [] } });
  const havuz = JSON.stringify({ gun: "", deneme: 0, son: "", liste: [hazir('["short",30,6,"","",""]', "Yaralı tilki yavrusunu taşkından kurtarmak için buz tutmuş nehrin üstünden koşar", 2), hazir('["short",30,6,"","","","acik"]', "Genç garson yaşlı müşterinin parmağında annesiyle gömülen yüzüğü görür ve hesap sorar", 1)] });
  for (const [konusma, kalan] of [["kapali", /garson/], ["acik", /tilki/]]) {
    const { yolla, oku } = kur({ kv: { wiz_konusma: konusma, hazir_rastgele: havuz } });
    await yolla("/uret_rastgele");
    assert.deepEqual(oku("hazir_rastgele").liste.map((x) => kalan.test(x.karar.fikir)), [true], konusma);
  }
});

test("söz düzeltmesinin yanıtındaki konuşan adı okunmaz; kahraman konuşamıyorsa hikâye anlatıcıya göre baştan yazılır", async () => {
  const { yolla, oku, kayit } = kur({ hikayesi: (n) => hikaye(n, { sahneler: hikaye(n).sahneler.map((x, i) => (i === 2 ? { ...x, seslendirme: "Kızınız mı?" } : x)) }), sozler: SOZLER.map(([, x], i) => (i === 2 ? "(kahraman söylüyor): Kızınız mı? Peki o zaman beni niye aramadınız?" : x)) });
  await yolla("/konusma aile");
  assert.equal(oku("uret_kuyruk")[0].seslendirmeler[2], "Kızınız mı? Peki o zaman beni niye aramadınız?");
  assert.ok(kayit.ai.length);
  const sessiz = kur({ hikayesi: (n) => hikaye(n, { sahneler: hikaye(n).sahneler.map((x) => ({ ...x, konusan: "anlatici" })) }) });
  await sessiz.yolla("/konusma aile");
  const istekler = sessiz.kayit.ai.filter((x) => /senaristisin/.test(x.sistem)).map((x) => /KONUŞMALI VİDEO/.test(x.metin));
  assert.deepEqual(istekler, [true, false]);
});

test("ağzı örten söz atılır, konuşmayan ilk cümleye konuştuğu eklenir", () => {
  const cumlele = (m) => m.split(/(?<=[.!?])\s+(?=[A-Z])/);
  const ek = { kim: "kahraman", konusan: "the man", dinleyen: "the guard", iyelik: "his", cumlele, cekimMi: (c) => /shot/.test(c) };
  const x = konusanMetin("He grips the gate with both hands. His jaw tightens, a scarf pulled over his mouth. Wide shot of the yard.", ek);
  assert.equal(x, "He grips the gate with both hands, speaking to the guard. His jaw tightens. Chest-up medium close-up at eye level over the guard's blurred shoulder, the man's face three-quarters to the right, his whole mouth visible and in sharp focus.");
});

test("ses kişinin adına ve yaşına bakar: zamir, milliyet ve orta yaş yanıltmaz", () => {
  for (const [tarif, tur] of [
    ["A policewoman, 38, short blonde hair", "kadin_olgun"], ["A German woman in her 30s with blonde hair", "kadin_genc"], ["his mother, a woman in her 60s with silver hair", "kadin_yasli"],
    ["her father, a stern man of 58 in a black suit", "erkek_olgun"], ["A 28 year old mechanic with a woman's locket around his neck", "erkek_genc"],
    ["A middle-aged widow in a black shawl", "kadin_olgun"], ["A middle-aged man with a brown beard", "erkek_olgun"], ["A young man with grey hair and a scar", "erkek_genc"],
    ["A nurse, 24, her hair in a braid", "kadin_genc"], ["A man of 1.85 m with a short beard", "erkek_olgun"],
  ]) assert.equal(sesSec(tarif).replace(/\d$/, ""), tur, tarif);
});

test("ağzı örten iş konuşan sahnede kalmaz, cümle öznesiz kalmaz; iki noktalı söz etiket sanılmaz", () => {
  const ek = { kim: "kahraman", konusan: "the woman", dinleyen: "the guard", iyelik: "her", cumlele: (m) => m.split(/(?<=[.!?])\s+/), cekimMi: () => false };
  for (const c of ["She lifts the glass to her lips and speaks to him.", "She holds the letter close to her mouth.", "She wipes her chin with a napkin."])
    assert.match(konusanMetin(c, ek), /^The woman speaks to the guard\. Chest-up/, c);
  assert.match(konusanMetin("She speaks to the guard, holding the letter close to her mouth. Her jaw tightens.", ek), /^She speaks to the guard\. Her jaw tightens\. Chest-up/);
  assert.equal(sozuTemizle("Elif: Gitme!"), "Gitme!");
  for (const x of ["Dinle: bu ev senin değil!", "Söyle: kimdi o adam?"]) assert.equal(sozuTemizle(x), x);
});
