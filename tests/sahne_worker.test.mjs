// Kuyruktaki işin yalnız bir sahnesinin değişmesi (cloudflare_worker.js sahneDegistir, istek.js sahneleriAyir ve sahneIstegi).
import assert from "node:assert/strict";
import { readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { istenenTekSoz, sahneleriAyir } from "../video/telegram/istek.js";

// İşlev dışarı açık değil, panele araç olarak verilir (panelOrtami): dosyanın bir kopyası onu dışarı açarak yüklenir.
const KAYNAK = new URL("../video/telegram/cloudflare_worker.js", import.meta.url);
const kopya = join(tmpdir(), `sahne_worker_${process.pid}.mjs`);
writeFileSync(kopya, readFileSync(KAYNAK, "utf8").replace(/from "\.\//g, `from "${new URL("./", KAYNAK).href}`) + "\nexport { panelOrtami };\n");
const { panelOrtami } = await import(pathToFileURL(kopya).href).finally(() => rmSync(kopya, { force: true }));

const KAHRAMAN = "A man in his late sixties, stout build, thick white beard, grey eyes behind round glasses, wearing a worn brown leather apron over a cream linen shirt, dark wool trousers and brown leather boots";
const DUNYA = "A narrow stone harbor in bright daylight under a clear pale blue sky. The calm green sea lies on the left, the red brick boathouse stands on the right. Dry grey stones, thick ropes and stacked wooden crates line the quay";
const KIZ = "Second character: the little girl, a seven-year-old girl, two braided pigtails, wearing a bright green knitted cardigan and a pale cotton dress";
const SAAT = "Key object: the pocket watch, a palm-sized dented silver pocket watch with a scratched round metal cover";
const STIL = "Real live-action film frame shot on 35mm, motivated natural light, visible skin pores, natural film grain, restrained color";
const EYLEM = [
  "He strides along the quay from right to left toward the sea, boots striking the stones, coat hem swinging. His jaw is set and his eyes stay fixed on the water. Loose ropes shift under his steps. Fine cracks run through the grey stone. Stacked crates stand in the foreground. Side light falls on his cheek. A waist-up tracking shot at eye level moves alongside him.",
  "He hauls the pocket watch chain out of a crate hand over hand, shoulders heaving, heels digging into the stones. The little girl grips the crate edge beside him. The chain slides over the wood and drops in loops. Splinters lift from the worn plank. The boathouse stands behind them. Side light catches his sleeves. A close-up handheld shot at chest height follows his hands and face.",
  "He kneels and lays the pocket watch in the little girl's open palms, arms trembling, back bending low. Her fingers close around it and her braids swing forward. The chain settles over her wrist. Scratches show on the silver cover. The sea moves behind them. Side light rims his beard. A waist-up push-in shot at eye level ends on both faces.",
];
const ARA = "Cold water strikes the pocket watch and runs off its cover. Macro insert shot of the dented silver watch cover, eye-level, shallow depth of field, gentle push-in";
const birlestir = (...x) => x.filter(Boolean).join(". ") + ".";
const isKur = (ek = {}) => {
  const sahne_promptlari = EYLEM.map((x, i) => birlestir(KAHRAMAN, DUNYA, i && KIZ, i && SAAT, x.slice(0, -1), STIL));
  return {
    id: "abc", konu: "Yaşlı saatçi limanda torununa saatini verir", tarz: "sinematik", karakter: KAHRAMAN, dunya: DUNYA, anlatici: "sinematik", sahne_promptlari, prompt: sahne_promptlari.join(" ||| "),
    seslendirmeler: ["Yaşlı saatçi yıllar sonra o limana yeniden dönüyordu!", "Sandığın dibinden çıkan bu zincir kime aitti acaba?", "Çünkü o saati torununa söz verdiği gün saklamıştı."],
    ara_cekimler: [{ sahne: 2, prompt: birlestir(KAHRAMAN, DUNYA, SAAT, ARA, STIL) }], kusurlar: ["eski kusur"], sure: 15, sahneler: 3, ...ek,
  };
};
const YAGMUR = "Elsewhere, on the same narrow stone harbor in dim daylight under a low dark grey rain sky, the rough green sea on the left, the red brick boathouse on the right, wet grey stones and thick ropes along the quay";
const ISLAK = EYLEM[1].replace("The chain slides over the wood and drops in loops.", "Heavy slanting rain pounds the crate and splashes off his shoulders.");
const ayni = (x = {}) => ({ goruntu_degisir: true, yer_degisir: false, soz_degisir: true, yer: "", prompt: EYLEM[1], ara: `${ARA}.`, seslendirme: "Sandığın dibinden çıkan bu zincir kime aitti acaba?", ikinci: null, ...x });

/** yanit: sırayla dönen yanıtlar; bitince sonuncusu tekrarlanır. */
async function degistir(yanit, { is = isKur(), sira = 1, istek = "yağmur yağsın", butce } = {}) {
  const sorulan = [];
  const liste = [yanit].flat();
  globalThis.fetch = async (_, init) => {
    const g = JSON.parse(init.body);
    sorulan.push(g.messages.map((m) => m.content).join("\n"));
    const c = liste[Math.min(sorulan.length, liste.length) - 1];
    return c ? new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(c) } }] })) : new Response("{}", { status: 500 });
  };
  const o = panelOrtami({ GROQ_API_KEY: "G" }, 42);
  const once = JSON.stringify(is);
  const r = await o.a.sahneDegistir(o.env, is, sira, istek, butce ? { butce } : undefined);
  assert.equal(JSON.stringify(is), once, "verilen iş değişmemeli");
  return { r, is, sorulan };
}
const otekiler = (r, is, sira) => is.sahne_promptlari.forEach((x, i) => i === sira || (assert.equal(r.senaryo.sahne_promptlari[i], x), assert.equal(r.senaryo.seslendirmeler[i], is.seslendirmeler[i])));

test("birleşik sahne metni parçalarına harfi harfine ayrılır; bir sahnesi bile düzene uymayan iş ayrılmaz", () => {
  const is = isKur();
  const p = sahneleriAyir(is);
  assert.deepEqual(p.sahneler.map((x) => [x.yer, x.prompt]), EYLEM.map((x) => ["", x]));
  assert.deepEqual([p.gorsel, p.ikinci.cumle, p.nesne.cumle, p.nesne.ad, p.sahneler[1].ara], [STIL, KIZ, SAAT, "pocket watch", `${ARA}.`]);
  const baska = isKur();
  baska.sahne_promptlari[2] = birlestir(KAHRAMAN, "Inside the dim boathouse, coiled ropes on brick walls", KIZ, EYLEM[2].slice(0, -1), STIL);
  assert.equal(sahneleriAyir(baska).sahneler[2].yer, "Inside the dim boathouse, coiled ropes on brick walls");
  const elle = isKur();
  elle.sahne_promptlari[0] = "He walks alone on a road at night.";
  for (const x of [elle, isKur({ dunya: "" }), isKur({ karakter: undefined }), isKur({ sahne_promptlari: [] })]) assert.equal(sahneleriAyir(x), null);
});

test("yağmur yağsın: yalnız o sahnenin yeri ve görüntüsü değişir, öteki sahneler, tarifler ve çizim tarzı harfi harfine kalır", async () => {
  const { r, is, sorulan } = await degistir(ayni({ yer_degisir: true, yer: YAGMUR, prompt: ISLAK }));
  assert.deepEqual([r.goruntu, r.soz, r.hata], [true, false, undefined]);
  otekiler(r, is, 1);
  const yeni = r.senaryo.sahne_promptlari[1];
  assert.ok(yeni.startsWith(`${KAHRAMAN}. ${YAGMUR}. ${KIZ}. ${SAAT}. He hauls`), yeni);
  assert.ok(yeni.includes("Heavy slanting rain pounds the crate") && !yeni.includes("clear pale blue sky") && yeni.endsWith(` ${STIL}.`));
  assert.equal(r.senaryo.prompt, r.senaryo.sahne_promptlari.join(" ||| "));
  // Yakın plan da artık yağmurlu yerdedir.
  assert.deepEqual(r.senaryo.ara_cekimler, [{ sahne: 2, prompt: birlestir(KAHRAMAN, YAGMUR, SAAT, ARA, STIL) }]);
  assert.deepEqual([r.senaryo.elle, r.senaryo.istek, r.senaryo.id, is.istek], [true, "2. sahne: yağmur yağsın", "abc", undefined]);
  assert.ok(sorulan.length === 1 && sorulan[0].includes('"""\nyağmur yağsın\n"""') && sorulan[0].includes("Yalnız 2. sahne değişecek"));
  // Yer değişmiyor dediyse kopyaladığı ana mekân yer sayılmaz.
  const kopya = await degistir(ayni({ yer_degisir: false, yer: DUNYA, prompt: ISLAK }), { istek: "su sıçrasın" });
  assert.ok(kopya.r.senaryo.sahne_promptlari[1].startsWith(`${KAHRAMAN}. ${DUNYA}. ${KIZ}. ${SAAT}. He hauls`));
  assert.deepEqual(kopya.r.senaryo.ara_cekimler, is.ara_cekimler);
  // İkinci değişiklik ilkinin üstüne gelir, istek birikir.
  const iki = await degistir({ ...ayni(), prompt: EYLEM[0].replace("He strides", "He sprints"), ara: undefined, seslendirme: "" }, { is: r.senaryo, sira: 0, istek: "daha hızlı koşsun" });
  assert.equal(iki.r.senaryo.sahne_promptlari[1], yeni);
  assert.ok(iki.r.senaryo.sahne_promptlari[0].includes("He sprints along the quay"));
  assert.equal(iki.r.senaryo.istek, "2. sahne: yağmur yağsın\n1. sahne: daha hızlı koşsun");
});

test("gece olsun: gündüz geçen videoda gece cümleleri çelişki sayılıp silinmez; vakti yazılmayan yer ana mekânın vaktini taşır", async () => {
  const gece = EYLEM[1].replace("Side light catches his sleeves.", "Moonlight catches his sleeves.");
  const { r } = await degistir(ayni({ yer_degisir: true, yer: "On the same stone harbor at night under a black starry sky, the dark sea on the left, the red brick boathouse on the right.", prompt: gece }), { istek: "gece olsun" });
  assert.match(r.senaryo.sahne_promptlari[1], /\. Elsewhere, on the same stone harbor at night under a black starry sky, the dark sea on the left, the red brick boathouse on the right\. .*Moonlight catches his sleeves\./);
  const vakitsiz = await degistir(ayni({ yer_degisir: true, yer: "Interior of the crowded red brick boathouse; coiled ropes on hooks, a long wooden workbench", prompt: ISLAK }), { istek: "kayıkhanenin içinde olsun" });
  const gunes = await degistir(ayni({ yer_degisir: true, yer: "Elsewhere, on the same stone harbor under a sunny pale sky, the sea on the left", prompt: ISLAK }), { is: isKur({ dunya: DUNYA.replace("bright daylight", "the dark night"), sahne_promptlari: isKur().sahne_promptlari.map((x) => x.replace("bright daylight", "the dark night")), ara_cekimler: undefined }), istek: "gündüz olsun" });
  assert.match(gunes.r.senaryo.sahne_promptlari[1], /sunny pale sky, the sea on the left\. /);
  assert.match(vakitsiz.r.senaryo.sahne_promptlari[1], /\. Inside the crowded red brick boathouse, coiled ropes on hooks, a long wooden workbench, in daylight\. /);
});

test("yalnız söz istenirse görüntü harfi harfine kalır; tırnak içinde verilen söz modelin değiştirdiği hâliyle değil olduğu gibi girer", async () => {
  const { r, is } = await degistir(ayni({ seslendirme: "Usta bu saati ona kendisinin verdiğini söyledi." }), { istek: "burda usta şöyle desin 'bu saati sana ben vermiştim'" });
  assert.deepEqual([r.goruntu, r.soz, r.senaryo.seslendirmeler[1]], [false, true, "bu saati sana ben vermiştim"]);
  assert.deepEqual([r.senaryo.sahne_promptlari, r.senaryo.ara_cekimler], [is.sahne_promptlari, is.ara_cekimler]);
  // Görüntü değişmiyor deyip yine de sahneyi baştan yazan modelin görüntüsü, söz değişmiyor deyip değiştirenin sözü alınmaz.
  const soz = await degistir(ayni({ goruntu_degisir: false, prompt: ISLAK, ara: "Rain hits the crate. Macro insert shot of the crate, eye-level", seslendirme: "Bu saati sana ben vermiştim." }), { istek: "sözü değiştir" });
  assert.deepEqual([soz.r.goruntu, soz.r.soz, soz.r.senaryo.sahne_promptlari], [false, true, is.sahne_promptlari]);
  const goruntu = await degistir(ayni({ soz_degisir: false, prompt: ISLAK, seslendirme: "Bu saati sana ben vermiştim." }), { istek: "yağmur sıçrasın" });
  assert.deepEqual([goruntu.r.goruntu, goruntu.r.soz, goruntu.r.senaryo.seslendirmeler], [true, false, is.seslendirmeler]);
  assert.deepEqual([istenenTekSoz('yanına "eski fener" yazan bir tabela koy'), istenenTekSoz('"tamam" desin'), istenenTekSoz("sözü “ben sözümü tuttum” olsun")], ["", "", "ben sözümü tuttum"]);
});

test("sahneye sığmayan söz alınmaz: görüntü değiştiyse eski söz kalır, yalnız söz değiştiyse nedeni söylenir", async () => {
  const uzun = "Sandığın dibinden çıkan bu paslı ve upuzun zincirin aslında kime ait olduğunu limandaki hiç kimse yıllardır bilmiyordu.";
  const a = await degistir(ayni({ yer_degisir: true, yer: YAGMUR, prompt: ISLAK, seslendirme: uzun }));
  assert.deepEqual([a.r.goruntu, a.r.soz, a.r.senaryo.seslendirmeler[1]], [true, false, a.is.seslendirmeler[1]]);
  assert.match(a.sorulan[1], /Önceki denemen:[\s\S]*- seslendirme: uzun/i);
  const b = await degistir(ayni({ seslendirme: uzun }), { istek: "sözü değiştir" });
  assert.match(b.r.hata, /süresine sığmadı/);
});

test("kusurlu deneme bir kez düzelttirilir; ikincisi daha iyi değilse ilki kalır", async () => {
  const donuk = ayni({ yer_degisir: true, yer: YAGMUR, prompt: ISLAK.replace(/^.*?stones\./, "He stands and looks at the camera in the rain.") });
  const { r, sorulan } = await degistir([donuk, ayni({ yer_degisir: true, yer: YAGMUR, prompt: ISLAK })]);
  assert.equal(sorulan.length, 2);
  assert.match(sorulan[1], /Bu denemede giderilecek kusurlar:\n- 2\. sahne/);
  assert.ok(r.senaryo.sahne_promptlari[1].includes("He hauls"));
  assert.deepEqual(r.senaryo.kusurlar, ["eski kusur"]);
  const kotu = await degistir([ayni({ yer_degisir: true, yer: YAGMUR, prompt: ISLAK.replace("The boathouse stands behind them.", "He looks at the camera in his hands.") }), donuk]);
  assert.ok(kotu.r.senaryo.sahne_promptlari[1].includes("He hauls"));
  assert.ok(kotu.r.senaryo.kusurlar.length === 2, kotu.r.senaryo.kusurlar.join());
});

test("Mert'in kendi istediği gök rengi, bakış ve uzak çekim koddan çevrilmez; istemediyse çevrilir", async () => {
  const yaz = async (ek, istek, prompt = EYLEM[1].replace("The boathouse stands behind them.", ek)) => (await degistir(ayni({ prompt }), { istek })).r.senaryo.sahne_promptlari[1];
  assert.match(await yaz("The sky turns a deep violet.", "gökyüzü mor olsun"), /The sky turns a deep violet\./);
  assert.doesNotMatch(await yaz("The sky turns a deep violet.", "adam hızlansın"), /deep violet/);
  assert.match(await yaz("He looks at the camera.", "sonunda kameraya baksın"), /He looks at the camera\./);
  assert.match(await yaz("He looks at the camera.", "adam hızlansın"), /He looks ahead\./);
});

test("sahneye yeni gelen kişi tarifiyle eklenir; ikinci kişisi olan videoda var olan tarif değişmez", async () => {
  const is = isKur();
  is.sahne_promptlari = EYLEM.map((x) => birlestir(KAHRAMAN, DUNYA, x.replaceAll("The little girl grips", "He grips").replaceAll("the little girl's open palms", "his own open palms").replace("Her fingers close around it and her braids swing forward", "His fingers close around it").replace("over her wrist", "over his wrist").replace("both faces", "his face").slice(0, -1), STIL));
  delete is.ara_cekimler;
  const kedi = { ad: "the grey cat", tarif: "a small grey tabby cat with yellow eyes, white paws and a torn left ear, short thick fur" };
  const prompt = EYLEM[1].replace("The little girl grips the crate edge beside him.", "The grey cat paws at the swinging chain beside him.");
  const { r } = await degistir(ayni({ prompt, ikinci: kedi, ara: undefined }), { is, istek: "yanına bi kedi gelsin" });
  assert.ok(r.senaryo.sahne_promptlari[1].includes(`. Second character: the grey cat, ${kedi.tarif}. He hauls`), r.senaryo.sahne_promptlari[1]);
  assert.ok(!r.senaryo.sahne_promptlari[2].includes("grey cat"));
  const var_ = await degistir(ayni({ prompt, ikinci: kedi }), { istek: "yanına bi kedi gelsin" });
  assert.ok(!var_.r.senaryo.sahne_promptlari[1].includes("Second character: the grey cat"));
});

test("etkileşimli bölümün son sözü ve konuşan kişinin ağzı korunur", async () => {
  const son = { yer: "", prompt: EYLEM[2].replace("The sea moves behind them.", "Fishing boats rock behind them."), seslendirme: "Peki sen olsan ne yapardın?" };
  const { r, is } = await degistir(son, { is: isKur({ konu: "Saat\n\nBu ETKİLEŞİMLİ bir dizinin 2. bölümü. Hikâye çözülmeden biter." }), sira: 2, istek: "arkada tekneler sallansın" });
  assert.deepEqual([r.goruntu, r.soz, r.senaryo.seslendirmeler[2]], [true, false, is.seslendirmeler[2]]);
  const kisi = { kim: "kahraman", ses: "a", ad: "usta" };
  const k = await degistir(ayni({ prompt: ISLAK, yer_degisir: true, yer: YAGMUR, ara: undefined }), { is: isKur({ konusanlar: [kisi, kisi, { kim: "ikinci", ses: "b", ad: "kız" }], ara_cekimler: undefined }) });
  assert.match(k.r.senaryo.sahne_promptlari[1], /speaking to the little girl/i);
  assert.match(k.sorulan[0], /"speaks" silinmez/);
  assert.deepEqual(k.r.senaryo.konusanlar, k.is.konusanlar);
});

test("olmayan sahne, boş istek, film, hazır video ve değişiklik yapmayan yapay zekâ nedenini söyler", async () => {
  const hata = async (x, y = ayni()) => (await degistir(y, x)).r.hata;
  assert.match(await hata({ sira: 3 }), /3 sahne var/);
  for (const sira of [-1, 0.5, NaN, undefined, "1"]) assert.match(await hata({ sira: sira ?? null }), /3 sahne var/);
  assert.match(await hata({ istek: " " }), /yazılmamış/);
  assert.match(await hata({ istek: `şöyle desin "${"uzun söz ".repeat(30)}"` }), /çok uzun/);
  assert.match(await hata({ is: isKur({ bolumler: [{}] }) }), /sahnesi yok/);
  assert.match(await hata({ is: isKur({ hazir_video: "x" }) }), /sahnesi yok/);
  assert.match(await hata({ is: isKur({ dunya: "" }) }), /ayrılamadı/);
  assert.match(await hata({}), /eski hâli aynen duruyor/); // aynısını geri yolladı
  assert.match(await hata({}, null), /eski hâli aynen duruyor/);
  assert.match(await hata({}, ayni({ prompt: "Yağmur yağıyor ve adam ıslanıyor, sahne çok güzel görünüyor." })), /eski hâli aynen duruyor/);
});

test("altı uzun sahne ve en uzun istekle de Groq'un 8000 token'lık dakikasına sığar", async () => {
  const uzun = isKur({ konu: "k".repeat(3000) });
  uzun.sahne_promptlari = Array.from({ length: 6 }, (_, i) => birlestir(KAHRAMAN, DUNYA, KIZ, SAAT, `${EYLEM[i % 3].slice(0, -1)}. ${"Water runs over the stones and pools there. ".repeat(6).trim().slice(0, -1)}`, STIL));
  uzun.seslendirmeler = Array.from({ length: 6 }, (_, i) => `${i}${"z".repeat(75)}.`);
  const { sorulan } = await degistir([ayni({ prompt: `${ISLAK} He stands.` })], { is: uzun, istek: "i".repeat(5000) });
  assert.ok(sorulan.length >= 2);
  for (const x of sorulan) assert.ok(x.length / 2.9 + 1400 < 7900, `${x.length} harf`);
});
