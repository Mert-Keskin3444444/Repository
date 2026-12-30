// Mert'in küçük isteklerinde doğru yazılmış kod boşuna geri çevrilmemeli; tehlikeli kod yine geri çevrilmeli.
import assert from "node:assert/strict";
import test from "node:test";
import { istekYap, ozellikDene } from "../tools/onarim/gelistir.mjs";
import { dosyalariOku, ekranlariCek, kopyada } from "../tools/onarim/is.mjs";
import { sinirla } from "../tools/onarim/kapi.mjs";

const dosyalar = dosyalariOku(new URL("../video/telegram", import.meta.url).pathname), panel = dosyalar["panel.js"];
const degis = (bul, koy) => {
  assert.equal(panel.split(bul).length, 2, `panel.js'te bir kez olmalı: ${bul}`);
  return panel.replace(bul, () => koy);
};
const KUYRUK = "panel.js:kuyrukEkrani", ONAY = '    onay ? `🔔 Onayını bekleyen: <b>${onay} video</b>` : null,\n    plan.length', SIL = 'dugme("🗑 Hepsini Sil", "/uret_temizle", "danger")';

test("yeni yazı örnek kayıtta çıkmasa da ekranın öteki hâllerinde aranır; yalnız adı ya da yeri değişen düğme geçer", async () => {
  for (const [istek, yer, bul, koy, dokun, beklenen] of [
    ["kuyruk boşken Kuyrukta iş kalmadı yazsın", KUYRUK, '"Kuyruk boş. Yeni Video', '"Kuyrukta iş kalmadı. Yeni Video', "/kuyruk", "Kuyrukta iş kalmadı"],
    ["Hepsini Sil düğmesinin adı Kuyruğu Boşalt olsun", KUYRUK, SIL, SIL.replace("Hepsini Sil", "Kuyruğu Boşalt"), "/kuyruk", "Kuyruğu Boşalt"],
    ["ana ekranda bugün kaç videonun hata verdiği de yazsın", "panel.js:anaEkran", ONAY, ONAY.replace("    plan", '    bugun.some((k) => k.durum === "hata") ? `❌ Bugün hata veren: <b>${bugun.filter((k) => k.durum === "hata").length}</b>` : null,\n    plan'), "/panel", "Bugün hata veren"],
    ["üretim sürerken kaçıncı işin yapıldığı yazsın", KUYRUK, "  const disi = await denemeDisi(o, kuyruk, h);\n  if (disi) s.push(\"\", `🧪", "  if (uretiyor) s.push(`${kuyruk.findIndex((k) => k.id === durum.id) + 1}. sıradaki iş yapılıyor`);\n  const disi = await denemeDisi(o, kuyruk, h);\n  if (disi) s.push(\"\", `🧪", "/kuyruk", "sıradaki iş yapılıyor"],
    ["geçmişte ana ekran düğmesi YouTube düğmesinden önce gelsin", "panel.js:gecmisEkrani", '[dugme("📺 YouTube Videolarım", "/videolar"), ANA]', '[ANA, dugme("📺 YouTube Videolarım", "/videolar")]', "/gecmis", "ÜRETİM GEÇMİŞİ"],
  ]) {
    const yama = degis(bul, koy) && `NEDEN: Oldu.\nDOSYA: panel.js\n<<<<<<< BUL\n${bul}\n=======\n${koy}\n>>>>>>> KOY\nDENEME: {"dokun":"${dokun}"}\nBEKLENEN: ${beklenen}`;
    const s = await istekYap({ dosyalar, istek, testler: async () => "", sor: async (m, x = {}) => ({ metin: x.yargic ? "EVET" : m[0].content.startsWith("You plan") ? `OKU: ${yer}` : yama }) });
    assert.equal(s.durum, "onarildi", `${istek}: ${s.denemeler[0]?.neden}`);
  }
});

test("kodu yazan ekranın o anki hâlini, kayıttaki değerleri ve çağrılan yardımcıları görür; istek yer sorusunun sonundadır", async () => {
  const sorulan = [];
  await istekYap({ dosyalar, istek: "kuyrukta her işin süresi de yazsın", testler: async () => "", sor: async (m) => (sorulan.push(m), sorulan.length > 1 ? { hata: "dur" } : { metin: `OKU: ${KUYRUK}` }) });
  assert.match(sorulan[0][1].content, /OWNER'S WISH: kuyrukta her işin süresi de yazsın$/);
  const yazan = sorulan[1][1].content;
  for (const x of [/SCREEN \/kuyruk NOW[^]*Başlık a1[^]*🗑 Hepsini Sil/, /durum is one of: yayinda, onay, yuklenemedi, hata, gizli/, /HELPERS IT CALLS[^]*export function ortalama\(gecmis, is[^]*const turu = \(y\) =>/, /SOURCE:\n\/\/ panel\.js, lines/]) assert.match(yazan, x);
  assert.ok(sorulan[1].reduce((n, m) => n + m.content.length, 0) < 14000, "yanıta yer kalır");
});

test("örnek kayıtta çalışan ama kayıt boşken ekranı bozan istek geri çevrilir", async () => {
  const yeni = degis("  const s = [`📋 <b>ÜRETİM KUYRUĞU</b>  •  ${kuyruk.length} iş`];", "  const s = [`📋 <b>ÜRETİM KUYRUĞU</b>  •  ${kuyruk.length} iş`, `İlk iş: ${e(kuyruk[0].baslik)}`];");
  const s = await kopyada(dosyalar, (eski) => kopyada({ ...dosyalar, "panel.js": yeni }, async (k) => ozellikDene(eski, k, { adimlar: [{ dokun: "/kuyruk" }], beklenen: "İlk iş:" }, await ekranlariCek(eski))));
  assert.match(s.hata, /Deneme kayıt boşken hata verdi: TypeError/);
});

test("kaydın alanını okumak işlev çağırmak sayılmaz; işi başlatan kod nasıl yazılırsa yazılsın geçmez", () => {
  const yer = "  const dilim = g.slice(p * N, p * N + N);\n  const s = [`🎞", araya = (kod, bas = "") => `${bas}${degis(yer, `${kod}\n${yer}`)}`, dugmesi = (x) => degis(SIL, x);
  const neden = (kod, ek) => sinirla(dosyalar, { "panel.js": kod }, "istek", ek).hata || "";
  for (const kod of ['  const n = g.filter((k) => k.durum === "hata" && k?.durum).length;', "  const durum = await uretimOku(o);\n  const ad = durum?.baslik;"]) assert.equal(neden(araya(kod)), "", kod);
  for (const kod of [
    "  const { uretimPoduAc } = o.a;\n  await uretimPoduAc(o.env);", "  const { isEkle } = o.a;\n  await isEkle(o.env, {});", "  const f = o.a.isEkle;\n  await f(o.env, {});", '  await o.a["isEkle"](o.env, {});',
    "  const f = isDegistir;\n  await f(o, g[0].id, () => {});", "  await [isDegistir][0](o, g[0].id, () => {});", "  g[0].durum(o);", "  g[0].durum?.(o);", '  g[0].durum = "yayinda";',
  ]) assert.match(neden(araya(kod)), /Korunan yere|İzin verilmeyen/, kod);
  assert.match(neden(araya("  await z.ekran(o);", 'import * as z from "./cizmeden.js";\n')), /Korunan yere|İzin verilmeyen/);
  assert.match(neden(araya("  const f = z.durum;", 'import * as z from "./cizmeden.js";\n')), /bütününü alan/);
  const mert = { adDegisir: true };
  assert.equal(neden(dugmesi('dugme("🗑 Boşalt", "/uret_temizle", "danger")'), mert), "");
  for (const [kod, ek] of [['dugme("🗑 Boşalt", "/uret_temizle", "danger")'], ['dugme("🗑 Boşalt", "/uret_sil", "danger")', mert], ['dugme("Yenile", "/uret_temizle")', mert], ["dugme(`${o.x}`, \"/uret_temizle\", \"danger\")", mert], [`${SIL}, dugme("Aç", "/uret_baslat")`, mert]])
    assert.match(neden(dugmesi(kod), ek), /silme düğmesi/, kod);
});
