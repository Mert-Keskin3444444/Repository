// Onarıcı uçtan uca: botun kendi fikri, yeniden başlatılan işler, kendi değişikliğini geri alması, nabız, tatbikat ve yapay zekâsız onarım. Ortamı onarici_ortami.mjs kurar.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { ORNEK, ORNEK_DENEMESI } from "../tools/onarim/ozellik_yaz.mjs";
import { BOZUK, DOSYA, boz, o, saglam, yama } from "./onarici_ornegi.mjs";
import { canli, canliYeri, defterYaz, deftere, dokun, git, kaynakKoy, kok, kuyrukVer, kv, onarici, sorulan, soyle, uzak, yanitla } from "./onarici_ortami.mjs";

test("botun kendi fikri: yeni özellik ekler, Mert'in beğendiğine benzetir, geri aldığını tekrarlamaz", async () => {
  kv.delete("hata_defteri");
  const FIKIR = "Fikir ajandası: yazdığın saatte haber verir";
  yanitla([`FIKIR: ${FIKIR}`, "YENI", `NEDEN: x\nKOD:\n\`\`\`js\n${ORNEK.replaceAll("/hatirlatici", "/fikir_ajandasi").replace("⏰ Hatırlatıcı", "🗒 Fikir Ajandası")}\`\`\`\n${ORNEK_DENEMESI.replaceAll("/hatirlatici", "/fikir_ajandasi")}`, "EVET"]);
  const s = await onarici("onar.mjs", { FIKIR_TURU: "yeni" });
  const k = deftere().at(-1);
  assert.deepEqual([k.durum, k.kendi, k.ekran], ["onarildi", true, "/fikir_ajandasi"], s.cikti + sorulan.at(-1));
  assert.match(s.soylenen, /Kendimi geliştirdim/);
  assert.match(await dokun(`/onarim begen ${k.imza}`), /Not ettim: Fikir ajandası/);
  assert.deepEqual(JSON.parse(kv.get("onarim_zevk")), { begenilen: [k.yer], istenmeyen: [] });
  defterYaz(deftere().filter((x) => x !== k).map((x) => (x.imza === k.imza ? { ...x, imza: "f0" } : x))); // ertesi gün
  yanitla(["fikrim yok"]);
  await onarici("onar.mjs", { FIKIR_TURU: "eski" });
  assert.match(sorulan[0], /THE OWNER LIKED THESE[^\n]*\nFikir ajandası/);
  await dokun("/onarim geri f0");
  assert.deepEqual(JSON.parse(kv.get("onarim_zevk")), { begenilen: [], istenmeyen: [k.yer] });
  assert.equal((await onarici()).cikti.includes("undefined"), false);
  assert.equal(deftere().at(-1).durum, "geri_alindi");
});

test("kendi fikrinde tutmayan kod günlükte okunur, Mert'in isteğinde yazılan hiç görünmez", async () => {
  kaynakKoy(saglam[DOSYA]);
  const tutmayan = 'NEDEN: x\nKOD:\n```js\nexport default { komut: "/olmaz" };\n```\n::error::uydurma';
  const is = { imza: "f9", ad: "istek", yer: "Gizli sözüm", istek: "Gizli sözüm", durum: "yeni", ilk: 1, son: 1, degisti: 1 };
  defterYaz([{ ...is, kendi: true }]);
  yanitla(["YENI", tutmayan, tutmayan, tutmayan]);
  const kendi = (await onarici()).cikti;
  assert.match(kendi, /^::group::3\. denemede yazdığı\n\| NEDEN: x[\s\S]*\/olmaz[\s\S]*^\| ::error::uydurma\n::endgroup::/m); // satır başına im konur: yazdığı şey günlüğe komut veremez
  defterYaz([is]);
  yanitla(["YENI", tutmayan, tutmayan, tutmayan]);
  const { cikti } = await onarici();
  assert.match(cikti, /istek: birakildi, 3 deneme/);
  assert.doesNotMatch(cikti, /olmaz|Gizli/);
});

test("Mert yapamadıklarını yeniden başlatınca kendi fikri de denenir, sonucu ona yazılır; elle biten iş defterde kapanır", async () => {
  kaynakKoy(saglam[DOSYA]);
  const FIKIR = "Deneme ajandası: yazdığın saatte haber verir";
  defterYaz([
    { imza: "t1", ad: "istek", yer: "TrendÖzet: üç konu", istek: "TrendÖzet", kendi: true, durum: "birakildi", not: "x", ilk: 1, son: 1, degisti: 1 },
    { imza: "f7", ad: "istek", yer: FIKIR, istek: FIKIR, kendi: true, durum: "birakildi", not: "Üç kez yazdım, denemelerden geçen bir hâli çıkmadı.", ilk: 1, son: 1, degisti: 1 },
  ]);
  assert.match(await soyle("burdaki yapamadıklarından bahsediyorum"), /YENİDEN BAŞLADIM[\s\S]*Deneme ajandası[\s\S]*kendi denemelerimden geçmedi/);
  yanitla([]);
  await onarici(); // günlük hak bitmiş: iş düşmez, sırada kalır
  assert.deepEqual(deftere().map((k) => k.durum), ["eklendi", "yeni"]);
  yanitla(["YENI", `NEDEN: x\nKOD:\n\`\`\`js\n${ORNEK.replaceAll("/hatirlatici", "/deneme_ajandasi").replace("⏰ Hatırlatıcı", "🗒 Deneme Ajandası")}\`\`\`\n${ORNEK_DENEMESI.replaceAll("/hatirlatici", "/deneme_ajandasi")}`, "EVET"]);
  const s = await onarici();
  assert.equal(deftere()[1].durum, "onarildi", s.cikti + sorulan.at(-1));
  assert.match(s.soylenen, /geliştirdim|İstediğin/);
});

test("kendi değişikliği hata çıkardıysa üstüne yama yazılmaz, değişiklik geri alınır", async () => {
  const commit = kaynakKoy(boz(saglam[DOSYA]));
  defterYaz([{ imza: "eski", ad: "istek", yer: "eski iş", durum: "onarildi", degisti: Date.now() - 60000, commit }]);
  kuyrukVer((x) => (delete x.seslendirmeler, x));
  assert.match(await dokun("/kuyruk"), /Hata/);
  yanitla([]);
  const s = await onarici();
  assert.deepEqual(deftere().map((k) => k.durum), ["geri_alindi", "onarildi"], s.cikti);
  assert.equal(sorulan.length, 0);
  assert.ok(!(await dokun("/kuyruk")).includes("Hata"));
});

test("40 gün değişmeyen depoya nabız yazılır: GitHub zamanlanmış işi kapatmasın", async () => {
  const depo = mkdtempSync(join(kok, "eski-"));
  git(kok, "clone", "-q", "-b", "feat/evrim-motoru", uzak, depo);
  const eski = new Date(Date.now() - 41 * 86400000).toISOString();
  execFileSync("git", ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "eski"], { cwd: depo, env: { ...process.env, GIT_COMMITTER_DATE: eski } });
  git(depo, "push", "-q", "origin", "HEAD:feat/evrim-motoru");
  await dokun("/onarim kapat");
  assert.equal((await onarici()).gecmis[0], "Onarıcının nabzı");
  assert.equal((await onarici()).gecmis[1], "eski");
  await dokun("/onarim ac");
});

test("kapalıyken ve video üretilirken koda dokunulmaz", async () => {
  await dokun("/gelistir Kuyruk ekranını kısalt");
  await dokun("/onarim kapat");
  assert.match((await onarici()).cikti, /kapalı/);
  await dokun("/onarim ac");
  kv.set("uretim_durum", JSON.stringify({ id: "a1", baslik: "x", asama: "çizim", ts: Date.now() }));
  assert.match((await onarici()).cikti, /Video üretiliyor/);
  kv.delete("uretim_durum");
  assert.equal(deftere().at(-1).durum, "yeni");
});

test("tatbikat: bilerek bozulan sürüm canlıdan kendiliğinden kalkar", async () => {
  const once = canli().join();
  const { cikti } = await onarici("tatbikat.mjs");
  assert.match(cikti, /canlıda kırık: { '\/yardim': '.*tatbikat.*' }/); // bot açılıyor, yalnız o ekran kırık
  assert.match(cikti, /Tatbikat başarılı/);
  assert.equal(canli().join(), once);
  assert.match(await dokun("/yardim"), /./);
});

test("canlı bot çökerse önceki sürüme bir kez dönülür", async () => {
  kaynakKoy(saglam[DOSYA]);
  const [klasor] = canli();
  const bozukKlasor = mkdtempSync(join(kok, "cokuk-"));
  cpSync(klasor, bozukKlasor, { recursive: true });
  writeFileSync(join(bozukKlasor, "cloudflare_worker.js"), "throw new Error('açılmaz');");
  writeFileSync(`${canliYeri}-onceki`, readFileSync(canliYeri));
  writeFileSync(canliYeri, `${bozukKlasor}\nbozuk`);
  assert.match((await onarici()).cikti, /önceki sürüme dönüldü/);
  assert.equal(canli()[0], klasor);
});

test("yapay zekâ hiç yanıt vermese de bilinen hatayı bot kendi onarır, yayınlar ve söyler", async () => {
  kaynakKoy(boz(saglam[DOSYA]));
  kv.delete("hata_defteri");
  kuyrukVer((x) => (delete x.seslendirmeler, x));
  assert.match(await dokun("/kuyruk"), /Hata/);
  yanitla([]);
  const s = await onarici("onar.mjs", { HAZIR_YAMA: "1" });
  assert.equal(deftere()[0].durum, "onarildi", s.cikti);
  assert.ok(!sorulan.some((x) => x.includes("ERROR: ")), "onarım yapay zekâya soruldu");
  assert.ok(!s.kod.includes(BOZUK));
  assert.match(s.soylenen, /Bir hatamı kendim onardım[\s\S]*bir bilgi eksikti/);
  assert.match(await dokun("/kuyruk"), /Dedemin gizli hatırası/);
});

test("eskiden bıraktığı hataya, yeni bir düzeltme öğrenince sessizce bir kez daha bakar; tutarsa yayınlar", async () => {
  kaynakKoy(boz(saglam[DOSYA]));
  kv.delete("hata_defteri");
  kuyrukVer((x) => (delete x.seslendirmeler, x));
  await dokun("/kuyruk");
  const eski = { ...deftere()[0], durum: "birakildi", not: "olmadı", yine: 2, degisti: Date.now() - 1000 };
  defterYaz([eski]);
  yanitla([]);
  const olmadi = await onarici("onar.mjs", { GECE_SAATI: "24" }); // hazır düzeltme kapalı: bildiği yetmiyor
  const beceri = Number(readFileSync(new URL("../tools/onarim/onar.mjs", import.meta.url), "utf8").match(/const BECERI = (\d+)/)[1]); // her yeni düzeltmede artar
  let [k] = deftere();
  assert.deepEqual([k.durum, k.not, k.degisti, k.beceri, k.gece], ["birakildi", "olmadı", eski.degisti, beceri, undefined], olmadi.cikti);
  assert.equal(olmadi.soylenen, "", "aynı kötü haber yeniden yazılmaz");
  assert.ok(!sorulan.some((x) => x.includes("ERROR: ")), "yapay zekânın hakkı harcanmaz");
  assert.ok(!/eskiden bıraktığım/.test((await onarici("onar.mjs", { GECE_SAATI: "24" })).cikti), "bir kez bakılır");

  defterYaz([eski]);
  const s = await onarici("onar.mjs", { GECE_SAATI: "24", HAZIR_YAMA: "1" });
  [k] = deftere();
  assert.equal(k.durum, "onarildi", s.cikti);
  assert.ok(!s.kod.includes(BOZUK));
  assert.match(s.soylenen, /Bir hatamı kendim onardım/);
});
