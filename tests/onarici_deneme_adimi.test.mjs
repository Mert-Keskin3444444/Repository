// Botun kendi yazdığı özellikte kod doğru, deneme satırları eksikse: eksik adımı bot kendi tamamlar, dosya yapay zekâya yeniden yazdırılmaz.
import assert from "node:assert/strict";
import { test } from "node:test";
import { ozellikYaz } from "../tools/onarim/ozellik_yaz.mjs";
import { saglam } from "./onarici_ornegi.mjs";

const HEDEF = (kalan = "Kalan izlenme: <b>${b.say(hedef)}</b>") => `export default {
  komut: "/izlenme_sayaci",
  ad: "👁️ İzlenme Sayacı",
  aciklama: "Haftalık hedefe ne kaldığını gösterir",
  saatler: ["09:00"],

  async ekran(b, [is]) {
    if (is === "ayarla") return b.sor("Haftalık izlenme hedefin kaç?", "5000");
    const { hedef } = await b.oku({ hedef: 0 });
    await b.goster([hedef ? \`${kalan}\` : "Henüz hedef belirlenmedi."], [[b.dugme("🔄 Yenile", "yenile"), b.dugme("🎯 Hedef Ayarla", "ayarla")]]);
  },

  async yanit(b, metin) {
    const hedef = Number(metin.replace(/\\D/g, ""));
    if (!hedef) return b.sor("Bir sayı yaz.", "5000");
    await b.sakla({ hedef });
    await b.goster(["✅ Hedefini kaydettim."]);
  },

  async zaman(b) {
    const { hedef } = await b.oku({ hedef: 0 });
    if (hedef) await b.bildir([\`Bu hafta hedefin \${b.say(hedef)} izlenme, iyi şanslar!\`]);
  },
};`;
/** Yapay zekâ sırayla verilen yanıtları yazar, bitince susar. */
async function yaz(...yanitlar) {
  const sorulan = [];
  const sor = async (m) => (sorulan.push(m.at(-1).content), yanitlar.length ? { metin: yanitlar.shift() } : { hata: "hakkı bitti" });
  return { ...(await ozellikYaz({ dosyalar: saglam, istek: "haftalık izlenme hedefime ne kaldığını göster", sor, testler: async () => "" })), sorulan };
}
const yanit = (adimlar, beklenen, kod = HEDEF()) => `NEDEN: Hedefe kalanı gösterir.\nKOD:\n\`\`\`js\n${kod}\n\`\`\`\n${adimlar.map((x) => `DENEME: ${JSON.stringify(x)}`).join("\n")}\nBEKLENEN: ${beklenen}`;
const AYARLA = { dokun: "/izlenme_sayaci ayarla" }, AC = { dokun: "/izlenme_sayaci" };

test("eksik deneme adımı tamamlanır, iş ilk yazışta biter", async () => {
  for (const [ne, metin] of Object.entries({
    "soru yanıtsız bırakılmış": yanit([AC, AYARLA], "Hedefini kaydettim"),
    "soru sorulmadan yazılmış": yanit([AC, { yaz: "5000" }], "Hedefini kaydettim"),
    "ekran hiç açılmadan yazılmış": yanit([{ yaz: "5000" }], "Hedefini kaydettim"),
    "yazı ana ekranda": yanit([AYARLA, { yaz: "5000" }], "Kalan izlenme: 5.000"),
    "yalnız ekran açılmış": yanit([AC], "Kalan izlenme: 5.000"),
    "yazı saati gelince çıkıyor": yanit([AC, AYARLA, { yaz: "5000" }], "Bu hafta hedefin 5.000 izlenme"),
  })) {
    const s = await yaz(metin, "EVET");
    assert.deepEqual([s.durum, s.denemeler.length, s.sorulan.length], ["onarildi", 0, 2], `${ne}: ${s.denemeler[0]?.neden || s.not}`);
    assert.match(s.sorulan[1], /"yaz":"5000"/, ne); // sonucu okuyan model gerçekten yapılan adımları görür
  }
});

test("soruyu sorup ekranı da çizen özellikte soru açık kalır: yanıtı özelliğe ulaşır", async () => {
  const kod = HEDEF().replace('if (is === "ayarla") return b.sor(', 'if (is === "ayarla") await b.sor(');
  assert.match(kod, /await b\.sor/);
  for (const adimlar of [[AC, AYARLA, { yaz: "5000" }], [AC, { yaz: "5000" }], [AC, AYARLA]]) {
    const s = await yaz(yanit(adimlar, "Hedefini kaydettim", kod), "EVET");
    assert.deepEqual([s.durum, s.denemeler.length], ["onarildi", 0], `${JSON.stringify(adimlar)}: ${s.denemeler[0]?.neden || s.not}`);
  }
});

test("beklenen söz başka sırayla yazıldıysa ya da yeri boş bırakıldıysa ekrana ikinci model bakar", async () => {
  for (const beklenen of ["İzlenme kalan: 5.000", "Kalan izlenme: {hedef}"]) {
    const s = await yaz(yanit([AC, AYARLA, { yaz: "5000" }, AC], beklenen), "EKRAN", "EVET");
    assert.deepEqual([s.durum, s.denemeler.length, s.sorulan.length], ["onarildi", 0, 3], `${beklenen}: ${s.denemeler[0]?.neden || s.not}`);
  }
  assert.equal((await yaz(yanit([AC, AYARLA, { yaz: "5000" }, AC], "Kalan izlenme: {hedef}"), "YANLIS: hedef 5.000 olmalı")).denemeler.length, 1);
});

test("ekrana hiç gelmeyen yazı geçmez; yapay zekâ neyi beklediğini ve son ekranda ne olduğunu okur", async () => {
  const s = await yaz(yanit([AC, AYARLA, { yaz: "5000" }], "Hedefin doldu"));
  assert.deepEqual([s.durum, s.denemeler.length], ["ertele", 1]);
  const { neden } = s.denemeler[0];
  assert.match(neden, /^BEKLENEN yazı denemede görünmüyor: "Hedefin doldu"/);
  assert.match(neden.slice(0, 250), /✅ Hedefini kaydettim\./); // deftere ve günlüğe ilk 250 harf yazılır
  assert.match(s.sorulan[1], /Hedefin doldu/);
});
