// Onarıcı uçtan uca: bot canlıda hata verir, onarıcı hatayı yeniden kurar, yapay zekâya yazdırır, dener, yayınlar.
// Bozuk onarımların canlı botu düşürmediği de burada denenir. Ortamı onarici_ortami.mjs kurar; dosya içinde sıra önemlidir, denemeler aynı botu sürdürür.
import assert from "node:assert/strict";
import { rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { BOZUK, DOSYA, DUZGUN, boz, saglam, yama } from "./onarici_ornegi.mjs";
import { GIZLI, defterYaz, deftere, dokun, kaynakKoy, kok, kuyrukVer, kv, onarici, sorulan, yanitla, yz } from "./onarici_ortami.mjs";

test("bot hatasını kendi onarır; işe yaramayan ve hatayı gizleyen yamalar geçmez", async () => {
  kaynakKoy(boz(saglam[DOSYA]));
  kuyrukVer((x) => (delete x.seslendirmeler, x));
  assert.match(await dokun("/kuyruk"), /Hata/);
  assert.equal(deftere()[0].durum, "yeni");

  yanitla([
    yama(BOZUK, `  try {\n  ${BOZUK}\n  } catch {}`), // gizleyen
    yama(BOZUK, `${DUZGUN}\n  // KIRMIZI`), // testi bozan
    yama(BOZUK, DUZGUN),
  ]);
  const s = await onarici();
  assert.equal(deftere()[0].durum, "onarildi", s.cikti);
  assert.equal(yz.length, 0);
  assert.match(sorulan[1], /ATTEMPT 1 FAILED: Hata try\/catch ile gizlenemez/);
  assert.match(sorulan[2], /Testlerden geçmedi: kırmızı satır yok/);
  assert.ok(!sorulan.join("").includes(GIZLI), "özel metin yapay zekâya gitti");
  assert.ok(s.kod.includes(DUZGUN) && !s.kod.includes(BOZUK) && !s.kod.includes("KIRMIZI"));
  assert.match(s.gecmis[0], /^Bot kendi hatasını onardı/);
  assert.match(s.soylenen, /Bir hatamı kendim onardım[\s\S]*Sesi yazılmamış iş/);
  assert.match(await dokun("/kuyruk"), /Dedemin gizli hatırası/); // canlı bot artık açılıyor
});

test("geri almak ekranı yeniden bozacaksa onarım yayında kalır ve Mert'e söylenir", async () => {
  await dokun(`/onarim geri ${deftere()[0].imza}`);
  const s = await onarici();
  assert.equal(deftere()[0].durum, "onarildi", s.cikti);
  assert.match(s.soylenen, /Geri alamadım[\s\S]*Canlıda ekranlar bozuldu/);
  assert.ok(s.kod.includes(DUZGUN));
  assert.ok(!(await dokun("/kuyruk")).includes("Hata"));
});

test("canlıda açılmayan onarım geri alınır: bot eski sürümle çalışmaya devam eder", async () => {
  kaynakKoy(boz(saglam[DOSYA]));
  kv.delete("hata_defteri");
  await dokun("/kuyruk");
  yanitla([yama(BOZUK, DUZGUN)]);
  writeFileSync(join(kok, "bozuk-yayin"), "");
  const s = await onarici();
  rmSync(join(kok, "bozuk-yayin"));
  assert.equal(deftere()[0].durum, "birakildi", s.cikti);
  assert.match(deftere()[0].not, /önceki sürüme döndüm/);
  assert.ok(s.kod.includes(BOZUK), "kod da geri alınmalı");
  assert.match(await dokun("/panel"), /MERT/i);
  assert.match((await onarici()).cikti, /yeni hata bulunmadı|hata buldum/); // aynı hataya ikinci kez yama yazılmaz
  assert.equal(deftere()[0].durum, "birakildi");
});

test("yapamadığı işi bırakmaz: gece, önceki nedenleri ve kendi eski onarımını bilerek yeniden dener", async () => {
  kaynakKoy(boz(saglam[DOSYA]));
  kv.delete("hata_defteri");
  await dokun("/kuyruk");
  const olmayan = [1, 2, 3].map((n) => yama(BOZUK, `${BOZUK}\n  const bos${n} = 0;`));
  yanitla([...olmayan]);
  const g = await onarici();
  let [k] = deftere();
  assert.deepEqual([k.durum, k.gece, k.yine, k.nedenler.length], ["birakildi", true, 1, 3], g.cikti);
  assert.match(g.soylenen, /henüz onaramadım[\s\S]*gece başka bir yoldan yeniden deneyeceğim/);
  assert.match(await dokun("/onarim"), /🌙 gece yeniden deneyeceğim/);

  const denendi = () => sorulan.some((x) => x.includes("ERROR: ")); // boş vakitte kendi fikrini sorması sayılmaz
  await onarici("onar.mjs", { GECE_SAATI: "0" }); // daha dört saat geçmedi
  assert.equal(denendi(), false);
  defterYaz([{ ...k, degisti: Date.now() - 5 * 3600000 }]);
  await onarici("onar.mjs", { GECE_SAATI: "24" }); // gündüz
  assert.equal(denendi(), false);

  yanitla([...olmayan]);
  const ikinci = await onarici("onar.mjs", { GECE_SAATI: "0" });
  [k] = deftere();
  assert.deepEqual([k.durum, k.gece, k.yine], ["birakildi", true, 2]);
  assert.equal(ikinci.soylenen, "", "her gece aynı kötü haber yazılmaz");
  assert.match(sorulan[0], /ON EARLIER DAYS THIS JOB FAILED[\s\S]*Yamadan sonra hata sürüyor/);
  assert.match(sorulan[0], /Your own earlier fix that worked \(\w+\.js\):\n- .*seslendirmeler\.length\);\n\+ .*seslendirmeler\?\.length/);

  defterYaz([{ ...k, degisti: Date.now() - 5 * 3600000 }]);
  yanitla([yama(BOZUK, DUZGUN)]);
  const s = await onarici("onar.mjs", { GECE_SAATI: "0" });
  [k] = deftere();
  assert.deepEqual([k.durum, k.gece, k.nedenler], ["onarildi", undefined, undefined], s.cikti);
  assert.match(s.soylenen, /Bir hatamı kendim onardım/);
});

test("yapay zekâya sorulmadan kapanan iş günlükte de görünür: çalışma sessiz bitmez", async () => {
  kaynakKoy(saglam[DOSYA]);
  const is = { imza: "h1", ad: "TypeError", yer: "/kuyruk", durum: "birakildi", gece: true, yine: 1, degisti: Date.now() - 5 * 3600000 };
  defterYaz([is]); // kaydı süresi dolup silinmiş
  const kayitsiz = await onarici("onar.mjs", { GECE_SAATI: "0" });
  assert.match(kayitsiz.cikti, /yeniden deniyorum\.\nHatanın ayrıntısı saklanamamış/);
  assert.deepEqual([deftere()[0].durum, deftere()[0].gece], ["birakildi", undefined]);
  defterYaz([{ ...is, kendi: true, tara: { dokun: "/kuyruk", ad: "yok" } }]); // ekran artık sorunsuz açılıyor
  const duzelmis = await onarici("onar.mjs", { GECE_SAATI: "0" });
  assert.match(duzelmis.cikti, /yeniden deniyorum\.\nKendi bulduğum hata artık çıkmıyor/);
  assert.equal(deftere()[0].durum, "duzelmis");
});
