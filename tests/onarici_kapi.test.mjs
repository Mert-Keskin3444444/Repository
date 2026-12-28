// Yamanın nelere dokunamayacağı ve boş vakitte hata arama.
import assert from "node:assert/strict";
import { test } from "node:test";
import { kapidanGecir, yamaOku } from "../tools/onarim/kapi.mjs";
import { hataAra } from "../tools/onarim/tara.mjs";
import { BASLIK, DOSYA, boz, o, saglam } from "./onarici_ornegi.mjs";

test("kapı: pod, para, anahtar, giriş ve yayın yollarına, testlere ve onarıcının kendisine yama geçmez", () => {
  const dene = (dosya, bul, koy, tur = "hata") => kapidanGecir(saglam, yamaOku(`DOSYA: ${dosya}\n<<<<<<< BUL\n${bul}\n=======\n${koy}\n>>>>>>> KOY`), tur).hata || "";
  for (const dosya of ["kv.js", "runpod.js", "onarim.js", "kaset.js"].filter((d) => saglam[d])) assert.match(dene(dosya, "a", "b"), /korunan dosya/, dosya);
  assert.match(dene("../../tests/x.test.mjs", "a", "b"), /adlı dosya yok/);
  for (const [kod, neden] of [
    [`  await ${o}.a.uretimPoduAc(${o}.env);`, /Korunan yere/], [`  await ${o}.a.podSil("x");`, /Korunan yere/], [`  const a = ${o}.env.RUNPOD_API_KEY;`, /Korunan yere/],
    ['  await fetch("https://ornek.com");', /dış bağlantı/], ["  globalThis.x = 1;", /çalıştırma ortamı/], [`  await ${o}.env.CHAT_MEMORY.delete("x");`, /kayıt silme/], ["  while (true) {}", /bitmeyen/],
    [Array.from({ length: 150 }, (_, i) => `  const s${i} = ${i};`).join("\n"), /çok büyük/],
  ]) for (const tur of ["hata", "istek"]) assert.match(dene(DOSYA, BASLIK, `${BASLIK}\n${kod}`, tur), neden, kod.slice(0, 60));
});

test("boş vakitte arama: eski kayıtta kapanan ekran bulunur, sağlam ekranda hata uydurulmaz", async () => {
  const b = await hataAra({ ...saglam, [DOSYA]: boz(saglam[DOSYA]) }, 0, [], ["/kuyruk"]);
  assert.match(b?.yer || "", /^\/kuyruk \(uret_kuyruk\.seslendirmeler yok\)/);
  assert.equal(await hataAra(saglam, 0, [], ["/kuyruk"]), null);
});
