// Asistan yarım, kısaltılmış ve yanlış yazılmış sözü anlar: söz defteri yazıyı açar, benzer örnekleri bulur; Mert'in önündeki videoyu bilir.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { ornekKayit } from "../tools/onarim/ornek.mjs";
import { podAcan, runpodTaklit } from "./runpod_taklit.mjs";
import { onundekiMetni } from "../video/telegram/onundeki.js";
import { benzerSozler, celisir, DEFTER, harfDuzelt, sozMetni, yaziyiAc } from "../video/telegram/soz_defteri.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const ilkIs = (metin) => ((k) => (typeof k === "string" ? "" : `${k[0].is}:${k[0].deger || ""}`))(benzerSozler(metin)[0]?.karsilik || "");

function kur(yanit = "Tamam.") {
  const store = new Map(Object.entries(ornekKayit()).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)])), sorulan = [], runpod = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", GROQ_API_KEY: "G", RUNPOD_API_KEY: "K", YOUTUBE_CLIENT_ID: "i", YOUTUBE_CLIENT_SECRET: "s", YOUTUBE_REFRESH_TOKEN: "r",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  globalThis.fetch = async (url, init = {}) => {
    const govde = typeof init.body === "string" && init.body[0] === "{" ? JSON.parse(init.body) : null;
    if (String(url).includes("api.telegram.org")) return Response.json({ ok: true, result: { message_id: 900 } });
    if (String(url).includes("oauth2.googleapis.com")) return Response.json({ access_token: "x" });
    if (String(url).includes("runpod.io")) return runpodTaklit(String(url), init, runpod);
    if (!String(url).includes("groq.com") || !govde?.messages[0].content.startsWith("Sen Mert'in Telegram botundaki")) return Response.json({});
    sorulan.push(govde);
    return Response.json({ choices: [{ message: { content: yanit } }] });
  };
  const gonder = async (u) => {
    const bitecek = [];
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(u) }), env, { waitUntil: (x) => bitecek.push(x) });
    await Promise.all(bitecek);
  };
  return {
    store, sorulan, acan: () => runpod.filter(podAcan).length,
    yaz: (text, yanitlanan) => gonder({ message: { text, from: { id: 42 }, chat: { id: 42 }, ...(yanitlanan && { reply_to_message: { text: yanitlanan } }) } }),
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yonerge: () => sorulan.at(-1).messages.slice(0, 2).map((m) => m.content).join("\n"),
  };
}

test("kısaltma, ünlüsüz yazım ve yazım hatası açılır; hikâyeye ve doğru yazılana dokunulmaz", () => {
  for (const [soz, acik] of [
    ["kyrk gstr", "kuyruk göster"], ["vds kpt", "pod kapat"], ["ig bagla", "instagram bağla"], ["yt yrmlar", "youtube yorumlar"], ["bakye ne kdr", "bakiye ne kadar"], ["tmm knk", "tamam kanka"], ["otoplot ac", "otopilot aç"], ["istatsitik", "istatistik"],
  ]) assert.equal(yaziyiAc(soz), acik);
  for (const soz of ["kuyruğu göster", "bunun elleri garip", "çok yoruldum bugün", "yalnız kurt ve ay ışığı", "kapalı kapının ardında yaşayan yaşlı adam bir gün kapıyı açar ve kar yağdığını görür"]) assert.equal(yaziyiAc(soz), "", soz);
});

test("yarım ve kısaltılmış söz doğru işi bulur; hikâyeye iş örneği karışmaz", () => {
  for (const [soz, is] of [
    ["kyrk gstr knk", "ekran:kuyruk"], ["yorum var mı ya", "ekran:yorumlar"], ["vds kapat boşuna yanıyo", "pod_kapat:"], ["insta bağlıcam", "bagla:instagram"], ["at gitsin yt ye", "yayinla:"], ["aynısından yap bi tane", "yeniden_uret:"],
    ["gece bildirim atmasın", "ayar:23:00-08:00"], ["bunun elleri bozuk", "sorun_bildir:"], ["nzmn para kazanırım", "ekran:para_kazanma"], ["selam knk", ""], ["kaç video eder bu para", ""],
  ]) assert.equal(ilkIs(soz), is, soz);
  assert.equal(sozMetni("Yaşlı bir denizci fırtınada kaybolan oğlunu ararken sisin içinde eski gemisini görür ve içeriden oğlunun sesini duyar, sonra uyanır"), "");
});

test("defterdeki her iş asistanın gerçekten yapabildiği bir iştir ve kendi sözünü bulur", async () => {
  const b = kur();
  await b.yaz("peki sonra ne yapacağız acaba");
  const ozellik = b.sorulan[0].tools[0].function.parameters.properties.islemler.items.properties, tarif = ozellik.is.description;
  const secenekler = (ad) => new Set(tarif.match(new RegExp(`^${ad}: .*deger: ([\\w/]+)`, "m"))[1].split("/"));
  const [ekranlar, baglar] = [secenekler("ekran"), secenekler("bagla")];
  for (const [sozler, karsilik] of DEFTER) {
    const ilk = sozler.split("|")[0].trim();
    assert.equal(benzerSozler(ilk, 1)[0]?.soz, ilk, `"${ilk}" kendini bulmuyor`);
    for (const soz of sozler.split("|")) assert.ok(benzerSozler(soz.trim()).some((x) => x.karsilik === karsilik), `"${soz.trim()}" kendi karşılığını bulmuyor`);
    if (typeof karsilik === "string") continue;
    for (const v of karsilik) {
      assert.ok(ozellik.is.enum.includes(v.is), `${v.is} diye bir iş yok`);
      for (const alan of Object.keys(v)) assert.ok(alan === "is" || ozellik[alan], `${v.is}.${alan} diye bir alan yok`);
      if (v.is === "ekran") assert.ok(ekranlar.has(v.deger), v.deger);
      if (v.is === "bagla") assert.ok(baglar.has(v.deger), v.deger);
      if (v.is === "ayar") assert.match(tarif, new RegExp(`${v.id}=(?:[^,]*/)?${v.deger}(?:[/,]|$)`, "m"), `${v.id}=${v.deger}`);
      for (const alan of ["kalite", "bicim", "altyazi", "ses", "alan"]) if (v[alan]) assert.ok(ozellik[alan].enum.includes(v[alan]), `${alan}: ${v[alan]}`);
      if (v.is === "cizmeden_duzelt" && v.deger) assert.ok(secenekler("cizmeden_duzelt").has(v.deger), v.deger);
      // Örneğin değeri sözün kendisiyle uyuşmalı: "dikey olsun" yatay diye öğretilirse bot yanlış anlar.
      for (const soz of sozler.split("|")) {
        const istenen = soz.replace(/\S+ (?:değil|olmasın|istemiyorum)/g, ""); // "dikey olmasın yatay yap": istenen yatay
        const bicim = /yatay|uzun video/.test(istenen) ? "video" : /dikey|shorts/.test(istenen) ? "short" : "", saniye = soz.match(/(\d+) saniye/)?.[1];
        if (bicim) assert.equal(v.bicim || v.deger, bicim, soz);
        if (saniye) assert.equal(String(v.sure || v.deger), saniye, soz);
        if (/4k/.test(soz)) assert.equal(v.kalite || v.deger, "4K60", soz);
      }
    }
  }
});

test("doğru yazılmış söz yazım hatası sanılmaz: balık başlık, durdu durdur, sıralar sırada olmaz", () => {
  const dogru = "balık durdu değildir sıralar takım gemisi bakıyor üretiyor anlattı kazandı temizlik değişik geçiş izlemek zamanda sonucu makine sunucu klip bilerek hatırlatır çeviren açılacak ayakları bekleyecek düzeldi okunur hepsine";
  for (const soz of dogru.split(" ")) assert.equal(yaziyiAc(soz), "", soz);
  for (const [yazi, acik] of [["kasda ne kldı", "kasada ne kaldı"], ["yutupta ne var", "youtube'ta ne var"], ["rpr istemiyom artk", "rapor istemiyorum artık"], ["bşlık değşitir", "başlık değiştir"], ["hergün at", "her gün at"]]) assert.equal(yaziyiAc(yazi), acik);
});

test("ünlüsü düşmüş söz tamamlanır; okunabilen, başı ya da sonu başka olan söze dokunulmaz", () => {
  for (const [yazi, acik] of [["podlr gstr", "podlar göster"], ["kaç video yklendi bgn", "kaç video yüklendi bugün"], ["vdeoyu gzle", "videoyu gizle"], ["müzk olmasn", "müzik olmasın"], ["onu yynla", "onu yayınla"], ["ytda kaç abone var", "youtube'da kaç abone var"],
    ["ige at", "instagram'a at"], ["ytye at", "youtube'a at"], ["sn videoyu sl", "son videoyu sil"], ["bnm sesim olsun", "benim sesim olsun"]]) assert.equal(yaziyiAc(yazi), acik);
  for (const soz of ["stil", "gri", "klima", "planın", "tren", "spor", "kral", "film", "renk", "şans", "genç", "dört", "srt", "atm"]) assert.equal(yaziyiAc(soz), "", soz);
});

test("asistan açılmış yazıyı ve benzer örneği görür; kart açıldıysa ve mesaja yanıt verildiyse neyden söz edildiğini bilir", async () => {
  const b = kur();
  await b.yaz("vds acık kalmıs olmasın knk");
  assert.match(b.yonerge(), /AÇILMIŞ HÂLİ[^\n]*"pod aç?[ıi]?[^"]*kanka"[^]*"pod açık mı" → DURUM/);
  assert.ok(!b.yonerge().includes("ÖNÜNDEKİ"));
  await b.dokun("/is a1");
  await b.yaz("sunu ortaya koy iste");
  assert.match(b.yonerge(), /MERT'İN ÖNÜNDEKİ\n1 dk önce açtığı kart: kuyruktaki a1 "Başlık a1"/);
  await b.dokun("/kayit g1");
  await b.yaz("biraz daha renkli olsa keşke", "🎬 <b>Kayıp fener</b> bitti");
  assert.match(b.yonerge(), /üretilen g1 \(videoId abcdefghijk\) "Video g1"[^]*yanıt olarak yazdı \(veri\): "🎬 Kayıp fener bitti"/);
});

test("eski kart unutulur; yönerge en dolu hâlinde bile sınırı aşmaz", async () => {
  const env = { CHAT_MEMORY: { get: async () => ({ id: "a1", ts: 0 }) } }, d = { kuyruk: [{ id: "a1", baslik: "Fener" }], gecmis: [], diziler: [] };
  assert.match(await onundekiMetni(env, d, "", 60000), /açtığı kart: kuyruktaki a1 "Fener"/);
  assert.equal(await onundekiMetni(env, d, "", 3600000), "");
  const b = kur();
  b.store.set("uret_kuyruk", JSON.stringify(Array.from({ length: 30 }, (_, i) => ({ ...ornekKayit().uret_kuyruk[0], id: `u${i}`, baslik: "Uzun bir başlık ".repeat(5) }))));
  await b.dokun("/is u1");
  await b.yaz("bnu yynla gitsin knk", "x".repeat(900));
  const { messages, tools } = b.sorulan.at(-1);
  assert.ok(messages.reduce((t, m) => t + m.content.length, 0) + JSON.stringify(tools).length <= 16530);
});

test("alıştırmada öğrenilen ders ekibin örneğiyle çelişiyorsa kullanılmaz; Mert'in kendi sözünden öğrenilen hep kullanılır", async () => {
  const ders = (soz, is, deger, ek) => ({ ts: 1, soz, dogru: "x", isler: [{ is, ...(deger && { deger }) }], ...ek });
  assert.equal(celisir(ders("gece mesaj gelmesin sessiz saatleri aç", "ekran", "sessiz_saatler")), true);
  assert.equal(celisir(ders("gece mesaj gelmesin sessiz saatleri aç", "ayar", "23:00-08:00")), false);
  assert.equal(celisir(ders("uçan halıyı dürüp kaldır şuradan", "ekran", "kuyruk")), false);
  const b = kur();
  b.store.set("asistan_ders", JSON.stringify({ takilan: [], dersler: [ders("gece mesaj gelmesin sessiz saatleri aç", "ekran", "podlar", { kendi: true })] }));
  await b.yaz("gece mesaj gelmesin artık sessiz saatleri açıver bi zahmet be");
  assert.ok(!b.yonerge().includes("ÖĞRENDİKLERİN") && b.yonerge().includes("sessiz_saatler"));
  b.store.set("asistan_ders", JSON.stringify({ takilan: [], dersler: [ders("gece mesaj gelmesin sessiz saatleri aç", "ekran", "podlar")] }));
  await b.yaz("gece mesaj gelmesin artık sessiz saatleri aç");
  assert.match(b.yonerge(), /ÖĞRENDİKLERİN[^]*"deger":"podlar"/);
});

test("kısaltılmış ekran adı yapay zekâya sorulmadan açılır; iş yapan söz kısayoldan geçmez", async () => {
  const kisayol = async (soz) => {
    const b = kur();
    await b.yaz(soz);
    assert.equal(b.acan(), 0, soz);
    return b.sorulan.length === 0;
  };
  for (const soz of ["kyrk gstr", "kuyruğu aç", "bky gstr", "bakye ne kdr", "istatislik", "yrmlar gstr", "yorumları göster", "geçmişi göster", "onay bekleyenleri göster", "ayrlar", "rpr gstr", "tt bagla"]) assert.ok(await kisayol(soz), soz);
  assert.ok(await kisayol("onu yynla"), "bekleyen video yoksa bunu kod söyler");
  for (const soz of ["kyrktakini sil", "vdeo üret gece", "yrmlara cvp yaz", "istatistik kötü ya"]) assert.ok(!(await kisayol(soz)), soz);
});

test("Türkçe harfsiz yazılan mesajda \"su\" kesin kalıplarda \"şu\" okunur, su hikâyesine ve harfli mesaja karışılmaz", () => {
  for (const [yazi, olmali] of [
    ["ya bi video yap hani su kediler var ya balik kapan", "ya bi video yap hani şu kediler var ya balik kapan"],
    ["su an kac is var", "şu an kac is var"],
    ["Su videoyu sil kanka", "Şu videoyu sil kanka"],
    ["su dans eden robot var ya onu yap", "şu dans eden robot var ya onu yap"],
    ["sunu one al sunlari sil", "şunu one al şunlari sil"],
    ["video yap su altinda yuzen balik adamla", ""], ["bir de su altinda gecsin", ""], ["su iciyo kedi", ""], ["bi su damlasi dussun", ""],
    ["bi su perisi videosu yap", ""], ["su videosu yap bana", ""], ["su videolari yap hep", ""], ["hani su kaplumbagasi var ya onu yap", ""], ["hani su damlalari var ya", ""], ["bide su savasi olsun", ""],
    ["hani su altında yüzen kedi", ""], ["kuyruğu aç su an", ""], ["susuz kalan ordek suya kossun", ""],
  ]) assert.equal(harfDuzelt(yazi), olmali || yazi);
});
