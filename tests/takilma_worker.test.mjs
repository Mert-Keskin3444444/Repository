// Botun kalıpları ve söz okuyan işlevleri uzun, tekrarlı bir yazıda kilitlenmez. Bot kendi yazdığı kodu da bu testten geçirir.
// "20" ile 4.000 boşluk soylenenSira'yı 52 saniye, 2.000 "@a" ogren.js'i 11 saniye durduruyordu: bot o sürede hiç kimseye yanıt veremez.
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { registerHooks } from "node:module";
import { test } from "node:test";

const KOK = new URL("../video/telegram/", import.meta.url), BOY = 1000, SINIR = 250;
const SOZ_ADI = "metin|yazi|text|soz|x|s|m|t|konu|cumle|baslik";
// Dosyadaki her şey dışa açılmıyor: yüklenirken sonuna hepsini veren bir satır eklenir.
registerHooks({
  load(url, baglam, sonraki) {
    const y = sonraki(url, baglam);
    if (!url.startsWith(KOK.href)) return y;
    const kod = String(y.source), adlar = [...kod.matchAll(/^(?:export )?(?:const ([\p{L}_$][\p{L}\w$]*) = |function (\w+)\()/gmu)].map((m) => m[1] || m[2]);
    return { ...y, source: `${kod}\nexport const __hepsi = { ${[...new Set(adlar)].map((a) => `get ${a}() { return ${a}; }`).join(", ")} };\n` };
  },
});

const PARCA = [" ", "\n", ".", "-", "{", "\"", "'", "*", "_", "<", "<b>", "&", "a", "a ", "1", "1 ", "1.", "1,", "İ", "@a", "#a ", "/a ", "a-", "a, ", "A. ", "🎬 ", "https://", "20 saniye ", "video ", "videonun ", "2. sahne ", "ses ", "yap ", "değil ", "ikinci ", "köpek ve "];
const YAZILAR = ["", "20 "].flatMap((bas) => PARCA.flatMap((p) => ["", "x"].map((son) => [`${bas}${p.repeat(Math.ceil(BOY / p.length))}${son}`, JSON.stringify(`${bas}${p}…${son}`)])));
// Ortak makine ölçerken durabilir: 3 ms'lik metindenAyar 1 Ocak'ta iki kez üst üste 250 ms göründü ve ilgisiz bir PR'ı düşürdü. Duvar saati değil, işlemcinin gerçekten çalıştığı süre sayılır.
const sure = (f, yazi) => {
  const t = performance.now(), c = process.cpuUsage();
  try {
    f(yazi);
  } catch {
    // Yazıdan başka şey bekleyen işlev: hatası değil süresi ölçülür.
  }
  const { user, system } = process.cpuUsage(c);
  return Math.min(performance.now() - t, (user + system) / 1000);
};

test("uzun ve tekrarlı yazı botun hiçbir kalıbını ve söz okuyan işlevini kilitlemez", async () => {
  const agir = [], ag = globalThis.fetch;
  let kalip = 0, islev = 0;
  globalThis.fetch = () => { throw new Error("ağ yok"); };
  for (const dosya of readdirSync(KOK).filter((f) => f.endsWith(".js") && f !== "giris.js")) {
    const { __hepsi } = await import(new URL(dosya, KOK));
    for (const ad of Object.keys(__hepsi)) {
      let x;
      try {
        x = __hepsi[ad];
      } catch {
        continue; // şablonun içindeki satır, gerçek bir ad değil
      }
      let f;
      if (x instanceof RegExp) (f = (y) => y.replace(x, "")), kalip++;
      else if (typeof x === "function" && new RegExp(`^(?:function \\w+)?\\(?(?:n, )?(?:${SOZ_ADI})\\b`).test(x)) (f = /^function \w+\(n, /.test(x) ? (y) => x(5, y) : (y) => x(y, 6)), islev++;
      else continue;
      // Makine bir an yavaşlayabilir: ağır görünen bir kez daha ölçülür.
      const takilan = YAZILAR.find(([y]) => sure(f, y) > SINIR && sure(f, y) > SINIR);
      if (takilan) agir.push(`${dosya}: ${ad}, ${takilan[1]}`);
    }
  }
  globalThis.fetch = ag;
  assert.ok(kalip > 300 && islev > 100, `${kalip} kalıp, ${islev} işlev`);
  assert.deepEqual(agir, []);
});
