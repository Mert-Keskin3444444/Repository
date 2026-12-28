// Mert'in düz yazıyla anlattığı hikâye: iş emri, istemler, denetim ve düzeltme (video/telegram/istek.js), uçtan uca bot üzerinden.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { runpodTaklit } from "./runpod_taklit.mjs";
import { EMIR_ACIK_SON, bolusum, eksikSozler, emirDogrula, emirEksigi, emirGoruntu, emirKonusu, emirMetni, sigacakSahne, sozluKonu } from "../video/telegram/istek.js";

const { default: worker, SenaryoYazari, OrtakDeger } = await import("../video/telegram/cloudflare_worker.js");
const SIR = createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex");

const YAZI = "yaşlı bi balıkçı var torunu hasta ilaç karşı kıyıda. fırtınada denize açılıyo dalga tekneyi deviriyo ipe tutunuyo. sonunda karşıya varıyo ama torunu kıyıda onu bekliyo iyileşmiş. elinde dedesinin pirinç feneri olsun. adam 'ben sözümü tuttum' desin";
const EMIR = {
  kisiler: [{ ad: "yaşlı balıkçı", gorunus: "" }, { ad: "torunu", gorunus: "" }],
  yer: "fırtınalı deniz",
  olaylar: ["Yaşlı balıkçı hasta torununu evde bırakıp tekneye koşar.", "Fırtınada denize açılır.", "Dev dalga tekneyi devirir.", "Balıkçı ipe tutunup tekneye çıkar.", "Karşı kıyıya varır."],
  son: "Torunu iyileşmiş, kıyıda onu bekliyor.",
  ayrinti: [{ ne: "pirinç fener", en: "old brass lantern" }],
  bilgi: ["Karısı bu denizde kaybolmuştu."],
  sozler: ["ben sözümü tuttum"], istemez: [], duygu: "", gorunum: "", baslik: "",
  ozet: "Yaşlı bir balıkçı hasta torununa ilaç almak için fırtınada denize açılır, devrilen teknesine tutunur, karşıya varınca torununu iyileşmiş bulur.",
};
const SOZLER = [
  "Yaşlı balıkçı fırtınaya bakıp halatı çözdü!", "Dalgalar tekneyi kıyıdan uzağa sürükledi.", "Dev dalga tekneyi bir anda ters çevirdi.",
  "Elleri donarken ipi bırakmayı hiç düşünmedi.", "Karşı kıyının ışığı sisin içinden göründü.", "Torunu kıyıda durmuş, ona el sallıyordu.",
];
const senaryo = (n, sozler = SOZLER, fener = true) => ({
  baslik: "Yaşlı Balıkçı Fırtınaya Neden Açıldı?", kapak: "FIRTINA", aciklama: "Torunu için denize açılan yaşlı bir balıkçının uzun gecesi. Sen olsan açılır mıydın?",
  hashtagler: ["#deniz", "firtina", "hikaye"], nesne: null, ilk_yorum: "Sen olsan o fırtınada denize açılır mıydın?",
  karakter: `An elderly fisherman with a short white beard, a dark blue wool sweater and brown rubber boots${fener ? ", holding an old brass lantern" : ""}`,
  dunya: "A stormy grey sea with tall dark waves, a small wooden boat and a rocky shore under low clouds",
  kurgu: { amac: "İlacı karşı kıyıdan almak", engel: "Büyüyen fırtına", donus: "Tekne devrilir", final: "Torunu iyileşmiş, kıyıda bekliyor" },
  sahneler: Array.from({ length: n }, (_, i) => ({ olay: `Balıkçı ${i + 1}. adımı atar.`, seslendirme: sozler[i], prompt: "The elderly fisherman grips the wet rope and pulls hard while a tall wave lifts the small wooden boat and cold spray flies across the deck. ".repeat(4) })),
});
const TUR = [
  ["emir", "Bunu iş emrine çevir"], ["denetim", '"maddeler"'], ["duzeltme", "yalnız değiştirdiğin sahneler"], ["hikaye", '"basamaklar"'], ["goruntu", "Hikâye:\n{"],
];

function kur({ kv = {}, yanit = {}, yazar = true } = {}) {
  const store = new Map(Object.entries({ wiz_sure: "15", ...kv }));
  const kayit = { tg: [], ai: [] };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k),
    },
  };
  if (yazar) Object.assign(env, { YAZAR: nesneTaklit(SenaryoYazari, env), ORTAK: nesneTaklit(OrtakDeger, env) });
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null;
    const j = (x) => new Response(JSON.stringify(x));
    if (url.includes("api.telegram.org")) return kayit.tg.push(govde), j({ ok: true, result: { message_id: 900 } });
    if (url.includes("runpod.io")) return runpodTaklit(url, init, [], { pods: [], bakiye: 5 });
    if (!url.includes("groq.com")) throw new Error(url);
    const metin = govde.messages[1].content;
    const tur = TUR.find(([, iz]) => metin.includes(iz))?.[0] || "oteki";
    kayit.ai.push({ tur, metin, sistem: govde.messages[0].content });
    const n = Number(metin.match(/tam (\d+) sahne/)?.[1] || metin.match(/tam (\d+) öğelik/)?.[1] || 3);
    const c = tur in yanit ? yanit[tur](metin, kayit.ai.filter((x) => x.tur === tur).length) : tur === "emir" ? EMIR : tur === "denetim" ? { maddeler: Array.from({ length: n }, (_, i) => ({ no: i + 1, durum: "var", sahne: 1, cozum: "" })) } : tur === "oteki" || tur === "duzeltme" ? undefined : senaryo(6);
    return j({ choices: [{ message: { content: c === undefined ? "bozuk{" : JSON.stringify(c) } }] });
  };
  const gonder = async (u) => {
    let is;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": SIR }, body: JSON.stringify(u) }), env, { waitUntil: (p) => (is = p) });
    await is;
    await env.YAZAR?.calistir();
  };
  return {
    env, store, kayit, tur: (t) => kayit.ai.filter((x) => x.tur === t),
    yaz: (text, soru) => gonder({ message: { text, from: { id: 42 }, chat: { id: 42 }, ...(soru ? { reply_to_message: { message_id: 900, text: soru, from: { is_bot: true } } } : {}) } }),
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    kuyruk: async () => (await (await worker.fetch(new Request("https://w/kuyruk_api", { headers: { "x-mert-key": "K" } }), env, {})).json()).queue,
  };
}

test("iş emri temizlenir: boş yanıt boş kalır, İngilizcesi bozuk ayrıntı görüntüde aranmaz, özeti olmayan emir sayılmaz", () => {
  const e = emirDogrula({ ...EMIR, son: "yok", yer: "belirtilmemiş", ayrinti: [{ ne: "ezik saat", en: "kapağı ezik saat" }, "kırmızı şapka", { ne: "" }], olaylar: [{ olay: "Adam yürür." }, "", null, "*Kapı* açılır."] });
  assert.deepEqual([e.son, e.yer, e.olaylar], ["", "", ["Adam yürür.", "Kapı açılır."]]);
  assert.deepEqual(e.ayrinti, [{ ne: "ezik saat", en: "" }, { ne: "kırmızı şapka", en: "" }]);
  assert.deepEqual(emirEksigi(e, "a man walks"), []);
  const ayarli = emirDogrula({ ...EMIR, gorunum: "short, Vertical, 4k, large colorful subtitles.", istemez: ["altyazı", "kedi videosuna benzemesi", "müzik olmasın", "adamın konuşması"] });
  assert.deepEqual([ayarli.gorunum, ayarli.istemez], ["", ["kedi videosuna benzemesi", "adamın konuşması"]]);
  assert.equal(emirDogrula({ ...EMIR, gorunum: "black-and-white old film look, vertical, slow aerial shot" }).gorunum, "black-and-white old film look, slow aerial shot");
  for (const bozuk of [null, {}, { ozet: "kısa" }, { ozet: ["dizi"] }]) assert.equal(emirDogrula(bozuk), null);
});

test("yalnız tırnaklı ya da aynen istenen söz harfi harfine istenir, anlatım içindeki konuşma istenmez", () => {
  const soz = (metin, x = "saat çalışsın istiyorum") => emirDogrula({ ...EMIR, sozler: [x] }, metin).sozler.length;
  assert.equal(soz("kız geliyo diyoki saat çalışsın istiyorum usta bakıyo"), 0);
  assert.equal(soz("kız geliyo 'Saat çalışsın istiyorum!' diyo"), 1);
  assert.equal(soz("kız “saat çalışsın istiyorum” diyor"), 1);
  assert.equal(soz("kız saat çalışsın istiyorum desin"), 1);
  assert.equal(soz("bu lafı aynen koy saat çalışsın istiyorum"), 1);
  assert.equal(soz("Mert'in saati Ali'nin saat çalışsın istiyorum dediği"), 0);
});

test("olaylar sahnelere sırayla bölünür; süre söylenmediyse sahne sayısı olaylara göre artar, altıyı geçmez", () => {
  const e = (k) => ({ olaylar: Array.from({ length: k }, (_, i) => `olay ${i}`) });
  assert.deepEqual(bolusum(e(3), 3), [[1], [2], [3]]);
  assert.deepEqual(bolusum(e(8), 6).flat(), [1, 2, 3, 4, 5, 6, 7, 8]);
  assert.ok(bolusum(e(8), 6).every((x) => x.length));
  assert.deepEqual(bolusum(e(2), 4), [[], [], [], []]);
  assert.deepEqual([sigacakSahne(e(0), 3), sigacakSahne(e(5), 3), sigacakSahne(e(9), 3), sigacakSahne(e(2), 4)], [3, 5, 6, 4]);
});

test("ayrıntı ve söz denetimi: çoğul ve sıfat farkı kusur değildir, noktalama aranmaz", () => {
  assert.deepEqual(emirEksigi(EMIR, "He lifts two brass lanterns"), []);
  assert.equal(emirEksigi(EMIR, "He lifts the rope").length, 1);
  for (const [tek, cok] of [["candle", "candles"], ["bridge", "bridges"], ["house", "houses"], ["shoe", "shoes"], ["watch", "watches"], ["box", "boxes"], ["glass", "glasses"], ["lantern", "lanterns"], ["wolf", "wolves"], ["knife", "knives"], ["puppy", "puppies"], ["key", "keys"]])
    for (const [en, metin] of [[tek, cok], [cok, tek]]) assert.deepEqual(emirEksigi({ ayrinti: [{ ne: "x", en }] }, `two ${metin} here`), [], `${en} ${metin}`);
  assert.deepEqual(eksikSozler(EMIR, ["Adam fısıldadı: Ben sözümü tuttum!"]), []);
  assert.deepEqual(eksikSozler(EMIR, ["Sözünü tutmuştu."]), ["ben sözümü tuttum"]);
});

test("anlatılan hikâye: iş emri çıkar, bütün istemlere girer, süre olaylara göre uzar, kuyruktaki iş onu taşır", async () => {
  const b = kur();
  await b.yaz(`/uret ${YAZI}`);
  assert.equal(b.tur("emir").length, 1);
  assert.ok(b.tur("emir")[0].metin.includes(YAZI));
  const [h] = b.tur("hikaye");
  assert.ok(h.metin.includes("Dev dalga tekneyi devirir.") && h.metin.includes("Son: Torunu iyileşmiş") && h.metin.includes('"ben sözümü tuttum"'));
  assert.ok(h.metin.includes("bir sahnenin sözü söyler: Karısı bu denizde kaybolmuştu."));
  assert.ok(b.tur("denetim")[0].metin.includes("Sözlerde geçecek bilgi: Karısı bu denizde kaybolmuştu."));
  assert.ok(h.metin.includes("Sonu kanal sahibi yazdı") && !h.metin.includes('"final_adaylari"'));
  assert.match(h.metin, /1\. sahne: olay 1; 2\. sahne: olay 2/);
  assert.ok(b.tur("goruntu")[0].metin.includes('"old brass lantern" (pirinç fener)'));
  const [is] = await b.kuyruk();
  assert.deepEqual([is.sure, is.sahneler, is.sahne_promptlari.length, is.konu, is.istek, is.emirli], [25, 5, 5, EMIR.ozet, YAZI, true]);
  assert.ok(is.kusurlar.some((k) => /aynen söylenmesini istediğin söz geçmiyor: ben sözümü tuttum/.test(k)), is.kusurlar.join());
  assert.ok(!is.kusurlar.some((k) => /ayrıntı görüntüde yok/.test(k)));
});

test("isteğe uymayan hikâye değil uyan seçilir; ikisi de uymuyorsa yalnız eksik sahne düzeltilir", async () => {
  const eksik = (no) => ({ maddeler: Array.from({ length: 10 }, (_, i) => ({ no: i + 1, durum: no.includes(i + 1) ? "yok" : "var", sahne: 3, cozum: "tekne devrilsin" })) });
  const b = kur({ yanit: { denetim: (m, k) => eksik(k === 1 ? [3, 4] : [3]), duzeltme: () => ({ sahneler: [{ no: 3, olay: "Dev dalga tekneyi devirir, adam suya düşer.", seslendirme: "Ben sözümü tuttum diye bağırdı adam suda." }, { no: 4, olay: "Balıkçı ipe tutunur.", seslendirme: `${"Çok uzun bir söz ".repeat(20)}oldu.` }] }) } });
  await b.yaz(`/uret ${YAZI}`);
  assert.equal(b.tur("denetim").length, 2);
  const [d] = b.tur("duzeltme");
  assert.ok(d.metin.includes("- Olay: Dev dalga tekneyi devirir. (3. sahne): tekne devrilsin") && !d.metin.includes("- Olay: Balıkçı ipe"));
  const [is] = await b.kuyruk();
  assert.equal(is.seslendirmeler[2], "Ben sözümü tuttum diye bağırdı adam suda.");
  assert.deepEqual([is.seslendirmeler[1], is.seslendirmeler[3]], [SOZLER[1], SOZLER[3]]); // sese sığmayan düzeltme alınmaz
  assert.match(is.ai_izi, /isteğe uymayan: 3\/2; .*isteğe göre düzeltildi: 2 madde/);
  assert.ok(!is.kusurlar.some((k) => /aynen söylenmesini/.test(k)));
});

test("aynen söylensin dediği cümleyi son düzeltme turları bozamaz; yalnız yanına ekleyebilir", async () => {
  const soylenen = [...SOZLER.slice(0, 4), "Ben sözümü tuttum!", SOZLER[5]]; // kısa: sözleri düzelten tur onu uzatmak ister
  const dene = async (yeni) => {
    const sozler = SOZLER.map((x, i) => (i === 4 ? yeni : x));
    const oteki = (m) =>
      m.includes('"okuma"') ? { okuma: sozler.map((x, i) => ({ kusur: i === 4 ? "bozuk" : "yok", yer: "", yeni: i === 4 ? yeni : "" })) }
      : m.includes('"seslendirmeler"') ? { baslik: "Yaşlı Balıkçı Fırtınaya Neden Açıldı?", seslendirmeler: sozler }
      : m.includes("Paketin TAMAMINI") ? senaryo(5, sozler) : undefined;
    const b = kur({ yanit: { hikaye: () => senaryo(5, soylenen), goruntu: () => senaryo(5, soylenen), oteki } });
    await b.yaz(`/uret ${YAZI}`);
    const istenen = b.tur("oteki").filter((x) => x.metin.includes('"seslendirmeler"'));
    assert.ok(istenen.length && istenen[0].metin.includes('("ben sözümü tuttum" sözü harfi harfine kalır'));
    assert.ok(b.tur("oteki").some((x) => x.metin.includes("Paketin TAMAMINI")));
    return (await b.kuyruk())[0];
  };
  const bozan = await dene("Verdiği sözü o gece tutmuş oldu.");
  assert.equal(bozan.seslendirmeler[4], "Ben sözümü tuttum!");
  assert.ok(!bozan.kusurlar.some((k) => /aynen söylenmesini/.test(k)));
  assert.equal((await dene("Ben sözümü tuttum diye bağırdı kıyıya.")).seslendirmeler[4], "Ben sözümü tuttum diye bağırdı kıyıya.");
});

test("istenen ayrıntı görüntüye girmediyse kusur sayılır ve düzeltme turuna gider", async () => {
  const b = kur({ yanit: { goruntu: () => senaryo(6, SOZLER, false) } });
  await b.yaz(`/uret ${YAZI}`);
  const editor = b.kayit.ai.find((x) => x.sistem.includes("continuity"));
  assert.ok(editor.metin.includes('"old brass lantern" (pirinç fener)') && !editor.metin.includes('"emir"') && !editor.metin.includes(EMIR.olaylar[2]));
  const [is] = await b.kuyruk();
  assert.ok(is.kusurlar.some((k) => k.startsWith("istediğin ayrıntı görüntüde yok: pirinç fener")), is.kusurlar.join());
  assert.ok(b.kayit.ai.some((x) => x.tur !== "goruntu" && x.metin.includes('"the old brass lantern"')));
});

test("iş emri çıkarılamazsa video yine Mert'in kendi yazısıyla yazılır", async () => {
  const b = kur({ yanit: { emir: () => undefined } });
  await b.yaz(`/uret ${YAZI}`);
  assert.ok(b.tur("hikaye")[0].metin.includes(YAZI) && b.tur("hikaye")[0].metin.includes('"final_adaylari"'));
  const [is] = await b.kuyruk();
  assert.deepEqual([is.sure, is.konu, is.istek], [15, YAZI, YAZI]);
  assert.equal(is.emirli, undefined);
});

test("Şunu Değiştir uzun yazıyı kesmez: ilk yazı ve düzeltme birlikte iş emrine gider, süre değişmez", async () => {
  const is = { id: "k1", konu: EMIR.ozet, istek: YAZI, tarz: "", sure: 15, sahneler: 3, cozunurluk: "1080p60", tts: "voxcpm2", yayin_turu: "short", baslik: "Balıkçı", sahne_promptlari: ["a", "b", "c"], seslendirmeler: ["a.", "b.", "c."] };
  const b = kur({ kv: { uret_kuyruk: JSON.stringify([is]) } });
  const duzeltme = `sonda torunu ona sarılsın. ${"martılar da olsun. ".repeat(50)}yağmur dursun`;
  await b.dokun("/duzenle istek k1");
  await b.yaz(duzeltme, b.kayit.tg.find((x) => /Senaryo isteği/.test(x?.text)).text);
  const [e] = b.tur("emir");
  assert.ok(e.metin.includes(YAZI) && e.metin.includes(duzeltme) && e.metin.includes(`Bundan önce konuşulan (yalnız bu videoyla ilgiliyse kat; çelişen yerde yukarıdaki yazı geçerli): "${EMIR.ozet}"`));
  const [yeni] = await b.kuyruk();
  assert.deepEqual([yeni.id, yeni.sure, yeni.sahneler], ["k1", 15, 3]);
  assert.ok(yeni.istek.startsWith(YAZI) && yeni.istek.endsWith("yağmur dursun"));
  assert.match(b.tur("hikaye")[0].metin, /1\. sahne: olay 1; 2\. sahne: olay 2 ve 3; 3\. sahne: olay 4 ve 5/);
});

test("botun kendi bulduğu konuya iş emri uygulanmaz", async () => {
  const b = kur({ kv: { "wiz:k1": JSON.stringify({ tarz: "Anime", fikir: "Işık saçan kapı" }) } });
  await b.dokun("/uret_sec k1");
  assert.equal(b.tur("emir").length + b.tur("denetim").length, 0);
  assert.ok(b.tur("hikaye")[0].metin.includes('"final_adaylari"'));
  assert.equal((await b.kuyruk())[0].istek, undefined);
});

test("en dolu iş emriyle de istek Groq'un 8000 token'lık dakikasına sığar", async () => {
  const uzun = (n) => "Usta titreyen elleriyle küçük gümüş saatin kapağını açar ve içine uzun uzun bakar ".repeat(9).slice(0, n);
  const dolu = {
    ...EMIR, olaylar: Array(8).fill(uzun(130)), bilgi: Array(3).fill(uzun(120)), yer: uzun(160), son: uzun(140), ozet: uzun(300), kisiler: Array(3).fill({ ad: "saatçi Hasan Usta", gorunus: uzun(110) }),
    ayrinti: Array(6).fill({ ne: "kapağı ezik gümüş cep saati", en: "dented silver pocket watch" }), istemez: Array(4).fill("adamın konuşması"), duygu: "masal gibi yumuşak", gorunum: "slow warm candle light", baslik: "içinde saat geçsin",
  };
  for (const emir of [dolu, { ...dolu, son: "" }]) {
    const b = kur({ yanit: { emir: () => emir } });
    await b.yaz(`/uret ${YAZI}`);
    for (const t of ["hikaye", "goruntu"]) {
      const { metin, sistem } = b.tur(t)[0];
      // groqJson isteğin kalanını yanıta bırakır: altı sahnelik hikâye 1.500, görüntü 2.600 token'dan kısa kalmaz.
      const kalan = 7900 - Math.ceil((metin.length + sistem.length) / 2.9);
      assert.ok(kalan >= (t === "hikaye" ? 2400 : 2700), `${t}: ${metin.length} harf, yanıta ${kalan}`);
    }
  }
});

test("sonunu yazmadığı hikâyede yazar son kurar ama onun anlattığını hayal ya da fotoğraf çıkaramaz", async () => {
  const b = kur({ yanit: { emir: () => ({ ...EMIR, son: "" }) } });
  await b.yaz(`/uret ${YAZI}`);
  const { metin } = b.tur("hikaye")[0];
  assert.ok(metin.includes('"Çünkü" ile başlayan') && metin.includes(EMIR_ACIK_SON) && !metin.includes("Sonu kanal sahibi yazdı") && !/"Aslında" ile başlayan|"final_adaylari":\[/.test(metin));
});

test("uzun yazı ile özet birlikte sığmazsa özet düşer, yazı kalır", () => {
  const uzun = "Köpek trene bakar. ".repeat(100).trim();
  assert.ok(sozluKonu("kısa özet", uzun, 2600).startsWith("kısa özet\n\n"));
  assert.ok(!sozluKonu("özet ".repeat(150), uzun, 2000).includes("özet özet") && sozluKonu("özet ".repeat(150), uzun, 2000).endsWith(uzun));
  assert.equal(sozluKonu("aynı", "aynı", 1500), "aynı");
  assert.ok(emirMetni(EMIR).length < 1200 && emirGoruntu(EMIR).length < 700 && emirKonusu(EMIR).includes("'ben sözümü tuttum'"));
});
