// Bot, denetçinin geçiremediği sahnenin olayını üretim sürerken sadeleştirir (kendi_kapat.js); kapanan kusur incelemede, derste ve raporda görünür.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import worker from "../video/telegram/cloudflare_worker.js";
import { dersleriYenile, nottanKusur } from "../video/telegram/inceleme.js";
import { NEDEN, kapatmaIstegi, olayKusuru } from "../video/telegram/kendi_kapat.js";
import { kendiRaporu, raporSatirlari } from "../video/telegram/kendi_rapor.js";

const oku = (ad) => readFileSync(new URL(`../video/${ad}`, import.meta.url), "utf8");
const SAHNE = {
  kusur: "eylem", soru: "Is the man thrusting his torso toward the anvil?", soz: "Demirci örsün üstüne eğildi.",
  olay: "He rises, turns and thrusts his torso toward the anvil, the broken bottle beside him. Dust hangs in the air.",
  kahraman: "An old blacksmith with a white beard.", kisiler: ["the granddaughter, a girl of nine"], nesne: "the glass bottle, a short amber bottle.", yer: "",
};
const IYI = "He leans over the iron anvil with both palms flat on it, the broken bottle beside him.";

function kur(yanit) {
  const store = new Map(), giden = [], tg = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  globalThis.fetch = async (url, init = {}) => {
    if (String(url).includes("api.telegram.org")) { tg.push(JSON.parse(init.body || "{}")); return Response.json({ ok: true, result: { message_id: 9 } }); }
    if (!String(url).includes("api.groq.com")) return Response.json({});
    giden.push(JSON.parse(init.body));
    const x = yanit(giden.length);
    return x === null ? Response.json({ error: { message: "rate limit" } }, { status: 429 }) : Response.json({ choices: [{ message: { content: JSON.stringify({ olay: x }) } }] });
  };
  const gonder = async (yol, veri, anahtar = "K") => worker.fetch(new Request(`https://w${yol}`, { method: "POST", headers: { "x-mert-key": anahtar }, body: JSON.stringify(veri) }), env, { waitUntil() {} });
  return { env, store, giden, tg, gonder };
}

test("geçmeyen sahnenin olayını bot tek işe indirir, istekte kusurun nedeni ve sahnenin sözü vardır", async () => {
  const b = kur(() => IYI);
  assert.equal((await b.gonder("/kuyruk_api/sahne", SAHNE, "yanlis")).status, 401);
  assert.equal(b.giden.length, 0);
  assert.deepEqual(await (await b.gonder("/kuyruk_api/sahne", SAHNE)).json(), { ok: true, olay: IYI });
  assert.equal(b.giden[0].model, "openai/gpt-oss-120b"); // sohbetin küçük modelinin hakkını yemez
  const istek = b.giden[0].messages.at(-1).content;
  for (const x of [SAHNE.olay, SAHNE.soz, SAHNE.soru, NEDEN.eylem, "Key object: the glass bottle", 'starting with the same word as now ("He")']) assert.ok(istek.includes(x), x);
  assert.ok(!istek.includes("Place:"));
});

test("olmayacak tarif sıradaki modele yazdırılır; yazılamazsa boş döner, pod eski karesiyle sürer", async () => {
  const b = kur((n) => (n === 1 ? "She runs to the camera and then falls." : IYI));
  assert.equal((await (await b.gonder("/kuyruk_api/sahne", SAHNE)).json()).olay, IYI);
  assert.equal(b.giden.length, 2);
  const yanit = await (await kur(() => null).gonder("/kuyruk_api/sahne", SAHNE)).json();
  assert.equal(yanit.ok, false);
  assert.equal(yanit.olay, undefined);
  for (const v of [null, {}, { ...SAHNE, kusur: "yuz" }, { ...SAHNE, kusur: "constructor" }, { ...SAHNE, olay: "" }]) {
    const bos = kur(() => IYI);
    assert.equal((await (await bos.gonder("/kuyruk_api/sahne", v)).json()).ok, false);
    assert.equal(bos.giden.length, 0);
  }
});

test("tarif hikâyeyi değiştiremez", () => {
  const bak = (x, ek) => olayKusuru(x, { ...SAHNE, ...ek });
  assert.equal(bak(IYI), "");
  assert.equal(bak("He leans over the anvil, the bottle beside him."), "hâl"); // kırık şişe yazılmazsa sağlam çizilir
  // Yerin çatlağı, duran sandık ve ıslak etek hikâyenin hâli değildir
  assert.equal(bak("He kneels beside the camel tracks in the sand.", { olay: "He kneels on the cracked clay, his coat soaked. The crate lies on his right. He scans the camel tracks.", kisiler: [], nesne: "the camel tracks, a faint line." }), "");
  assert.equal(bak("She leans over the iron anvil, the broken bottle beside her."), "kişi");
  assert.equal(bak("He leans over the anvil beside the granddaughter, the broken bottle near him."), "kişi"); // eski olayda yoktu
  assert.equal(bak("The broken bottle lies on the iron anvil."), "kişi"); // kahraman kayboldu
  assert.equal(bak("He leans over the broken bottle in a close-up shot."), "söz");
  assert.equal(bak("He leans over the broken bottle without touching it."), "söz");
  assert.equal(bak("Yaşlı adam kırık şişenin üstüne eğiliyor."), "harf");
  assert.equal(bak("He leans."), "boy");
  assert.equal(bak("He leans over the broken glass on the iron anvil."), "eşya"); // eşyanın adı kaybolursa denetçi onu bir daha sormaz
  assert.equal(bak("He leans over the iron anvil.", { olay: "He leans and thrusts his torso.", kusur: "nesne" }), "eşya");
  const kizli = { olay: "He runs and waves to the granddaughter." };
  assert.equal(bak("He walks beside the granddaughter.", kizli), "");
  assert.equal(bak("He walks along the snowy street.", kizli), "kişi");
  // 31 Aralık 2026: torununu kucağına alan ustanın atkısı çocuğun üstünde sanıldı. Atkıyı anan olayda denetçi onu bir daha sormazdı.
  const kucak = { kusur: "sizma", soru: "Can you see the teal scarf on the grandson?", olay: "He lifts the grandson into his arms, the grandson’s small hands clutching the goat’s fur as they step off the plank together.", kisiler: ["the grandson, a small boy"], nesne: "" };
  assert.equal(bak("He holds the grandson in his arms beside the white goat.", kucak), "");
  assert.equal(bak("He holds the grandson in his arms, his teal scarf around his neck.", kucak), "giysi");
  assert.equal(bak("He stands beside the white goat.", kucak), "kişi");
  assert.equal(bak("The camels walk in a line across the sand.", { olay: "The camels run and jump and roll in the sand.", kisiler: [] }), "");
});

test("iki kez çizilen hayvan yeni olayda bir kez anılır (edlce93w, 2 Ocak)", async () => {
  const sahne = {
    ...SAHNE, kusur: "ikiz", soru: "Can you see more than one dog in this image?", kisiler: ["the mother, a 70-year-old woman", "the dog, a golden Labrador Retriever"], nesne: "the leash, a white nylon leash.",
    olay: "He pauses midway while his mother watches from the street edge, hand reaching toward the leash. The dog lies across his shoulders, behind the neck. The leash trembles, the dog’s ears perk up.",
  };
  const iki = "He holds the leash with the dog lying across his shoulders as his mother watches, the dog's ears up.", bir = "He stands on the slope with the dog lying across his shoulders, the leash in his hand, as his mother watches.";
  assert.equal(olayKusuru(iki, sahne), "ikiz");
  assert.equal(olayKusuru(bir.replace("the dog", "two dogs").replace("as his mother", "and the dog, as his mother"), sahne), "ikiz");
  assert.equal(olayKusuru(bir, sahne), "");
  assert.equal(olayKusuru(iki, { ...sahne, kusur: "eylem" }), ""); // başka kusurda köpeğin kulağı anılabilir
  const b = kur((n) => (n === 1 ? iki : bir));
  assert.equal((await (await b.gonder("/kuyruk_api/sahne", sahne)).json()).olay, bir);
  assert.equal(b.giden.length, 2);
  // Hangi adların kalacağı ve hayvanın nerede olduğu istekte yazar: yazmazken yerel modelin dört tarifinden üçü köpeği ya da anneyi unuttu
  const istek = b.giden[0].messages.at(-1).content;
  for (const x of ["Each of these words must be in it: mother, dog, leash.", 'Write the word "dog" exactly once. The dog stays where it is now: "The dog lies across his shoulders, behind the neck."']) assert.ok(istek.includes(x), x);
  assert.ok(!kapatmaIstegi({ ...sahne, kusur: "eylem" }).includes("exactly once"));
  assert.ok(!kapatmaIstegi({ ...SAHNE, nesne: "" }).includes("must be in it")); // torun eski olayda yoktu
  // Kişi sayısı sorulduğunda sorunun içinde hayvan adı yoktur
  assert.equal(olayKusuru("She stands facing the wide mirror with one palm on the table.", { olay: "She leans toward the mirror and turns.", kusur: "ikiz", soru: "Is there exactly one person in the room, not counting reflections in the mirror?" }), "");
});

test("çekim sözü hikâyenin kendi eşyasıysa alınır, sadeleşmesi gereken söz eskisinde geçse de alınmaz", () => {
  const bak = (yeni, olay, nesne = "") => olayKusuru(yeni, { olay, nesne, kusur: "nesne" });
  assert.equal(bak("She holds the old photograph in both hands.", "She rises, turns and clutches the photograph.", "the old photograph, a faded print."), "");
  assert.equal(bak("He holds the iron frying pan over the stove.", "He grabs the pan and tosses it."), "");
  assert.equal(bak("He leans on the window frame.", "He rises and thrusts his torso at the window."), "");
  assert.equal(bak("He lifts the old camera to his eye.", "He rises, turns and lifts the camera."), "");
  assert.equal(bak("She holds the letter in a photograph.", "She rises and clutches the letter."), "söz");
  assert.equal(bak("He walks toward the camera.", "He rises and walks."), "söz");
  assert.equal(bak("His face fills the frame.", "He rises and walks."), "söz");
  assert.equal(bak("He sits and then holds the cup.", "He sits, then holds the cup."), "söz");
});

test("podun sorduğu her kusurun nedeni botta yazar, notların sözü iki yanda aynıdır", () => {
  const py = oku("otonom_sadelestir.py");
  const turler = [...py.match(/^KAPANIR = \(([^)]+)\)/m)[1].matchAll(/"(\w+)"/g)].map((m) => m[1]);
  assert.deepEqual(turler.sort(), Object.keys(NEDEN).sort());
  assert.ok(Number(py.match(/^BEKLE_SN = (\d+)/m)[1]) * 1000 > Number(oku("telegram/kendi_kapat.js").match(/^const SURE_MS = (\d+)/m)[1]));
  for (const soz of ["bot kapattı", "kare doğruymuş, bot tarifi sadeleştirdi"]) {
    assert.ok(py.includes(`"${soz}"`), soz);
    assert.match(`${soz}: 2. sahne eylem`, new RegExp(oku("otonom_inceleme.py").match(/^NOT = re\.compile\(r"(.+)"\)/m)[1]));
  }
  assert.deepEqual(nottanKusur(["bot kapattı: 2. sahne eylem, 3. sahne kol", "kare doğruymuş, bot tarifi sadeleştirdi: 1. sahne nesne", "sade tarifle de geçmedi, eski kare kaldı: 4. sahne (yuz)", "denetçinin geçiremediği: 4. sahne el"]),
    { k: { el: [4] }, teknik: [], kapanan: { eylem: [2], el: [3] }, karisik: { esya: [1] } });
});

test("kapanan kusur mesajda ve raporda yazar, nottan götürmez, ders için yine sayılır", async () => {
  const b = kur(() => null);
  const inceleme = { is: "i1", videoId: "v", baslik: "Demirci", dersler: [], sahneler: [{ no: 1, soz: "Bir." }], resimler: [], notlar: ["bot kapattı: 2. sahne eylem"] };
  await b.gonder("/kuyruk_api/done", { inceleme });
  const mesaj = b.tg.find((m) => /VİDEO İNCELEMESİ/.test(m.text || "")).text;
  assert.match(mesaj, /🛠 2\. sahne: sahnedeki iş tarif edildiği gibi yapılmıyor <i>\(video bitmeden kendim düzelttim\)<\/i>/);
  assert.match(mesaj, /Üretim notlarında kusur yok/);
  const kayit = JSON.parse(b.store.get("inceleme"));
  assert.deepEqual([kayit.videolar[0].k, kayit.videolar[0].p, kayit.dersler], [{}, { eylem: [2] }, {}]);
  const rapor = await kendiRaporu(b.env);
  assert.equal(rapor.video.kapanan, 1);
  assert.match(raporSatirlari(rapor)[1], /kusur görmedim\. 1 kusuru video bitmeden kendim düzelttim\./);
  // İkinci videoda da tarif aynı kusuru doğurursa sonraki senaryo ona göre yazılır
  await b.gonder("/kuyruk_api/done", { inceleme: { ...inceleme, is: "i2", notlar: ["kare doğruymuş, bot tarifi sadeleştirdi: 1. sahne eylem"] } });
  assert.equal(JSON.parse(b.store.get("inceleme")).dersler.eylem.care, 0);
});

test("dersle yazılan videoda bot yine kapatmak zorunda kaldıysa ders tutmamıştır", () => {
  const v = (n, ek) => ({ is: `i${n}`, ts: 100 + n, k: {}, o: {}, d: ["eylem.0"], ...ek });
  const kayit = { videolar: [3, 2, 1].map((n) => v(n, { p: { eylem: [1] } })), dersler: { eylem: { care: 0, ts: 1 } }, tutan: {} };
  assert.deepEqual(dersleriYenile(kayit).degisen, ["eylem"]);
  const temiz = { videolar: [5, 4, 3, 2, 1].map((n) => v(n)), dersler: { eylem: { care: 0, ts: 1 } }, tutan: {} };
  assert.deepEqual(dersleriYenile(temiz).kalkan, ["eylem"]);
});
