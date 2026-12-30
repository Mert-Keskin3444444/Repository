// Başka açılış: yalnız ilk sahne değişir, eski video yerinde kalır, ikisi yayındayken hangisinin izlettiği ölçülür.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { mock, test } from "node:test";
import { acilisSonucu, tutmayanlar } from "../video/telegram/acilis.js";
import { runpodTaklit } from "./runpod_taklit.mjs";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const { GERCEK_OLAYLAR } = await import("../video/telegram/gercek.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const GUN = 86400000, V = "video000001", W = "video000002";

const KAHRAMAN = "A man in his late sixties, stout build, thick white beard, grey eyes behind round glasses, wearing a worn brown leather apron over a cream linen shirt, dark wool trousers and brown leather boots";
const DUNYA = "A narrow stone harbor in bright daylight under a clear pale blue sky. The calm green sea lies on the left, the red brick boathouse stands on the right. Dry grey stones, thick ropes and stacked wooden crates line the quay";
const STIL = "Real live-action film frame shot on 35mm, motivated natural light, visible skin pores, natural film grain, restrained color";
const EYLEM = ["He strides along the quay from right to left toward the sea, boots striking the stones, coat hem swinging", "He hauls the heavy chain out of a crate hand over hand, shoulders heaving, heels digging into the stones", "He kneels and lays the silver watch on the stones, arms trembling, back bending low"].map(
  (x) => `${x}. His jaw is set and his eyes stay fixed on the water. Loose ropes shift under his steps. Fine cracks run through the grey stone. Stacked crates stand in rows behind him. Soft daylight falls from the left. Medium-full shot, eye-level, slow tracking camera`
);
const SOZLER = ["Yaşlı saatçi yıllar sonra o limana yeniden dönüyordu!", "Sandığın dibinden çıkan bu zincir kime aitti acaba?", "Çünkü o saati torununa söz verdiği gün saklamıştı."];
const isKur = (ek = {}) => {
  const sahne_promptlari = EYLEM.map((x) => `${[KAHRAMAN, DUNYA, x, STIL].join(". ")}.`);
  return { id: "abc123", konu: "Bir adam limanda eski bir sandık açar", baslik: "Limandaki Sandık", tarz: "sinematik", karakter: KAHRAMAN, dunya: DUNYA, anlatici: "sinematik", sahne_promptlari, prompt: sahne_promptlari.join(" ||| "), seslendirmeler: SOZLER, kusurlar: [], sure: 15, sahneler: 3, yayin_turu: "short", ...ek };
};
const UC = [
  { soz: "İhtiyarın elindeki kalın halat tam o anda kopuverdi!", goruntu: "Kahraman iskelede geriye savrulur, kopan halat havada kamçı gibi döner." },
  { soz: "Bu iskelede her sabah aynı ıslak ayak izi beliriyor.", goruntu: "Kahraman diz çöker, taşların üstündeki tek ıslak ize elini uzatır." },
  { soz: "Gün batmadan o zinciri bulamazsa her şeyi kaybedecek.", goruntu: "Kahraman sandıkların arasında koşar, denize doğru bakıp durur." },
];
const MERAK = "O zincir nereden çıktı?";
const YENI_SAHNE = { goruntu_degisir: true, yer_degisir: false, soz_degisir: true, yer: "", prompt: EYLEM[0].replace(/^[^.]+/, "He staggers backward on the quay as a thick rope snaps and whips through the air above him"), seslendirme: UC[0].soz, ikinci: null };

function kur({ videolar = [], kv = {}, acilislar = () => UC, sahne = () => YENI_SAHNE } = {}) {
  const store = new Map(Object.entries({ plan_kapali: "1", yorum_kapali: "1", ...kv }).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], b = { store, tg, videolar, acilislar, sahne, istekler: [], pod: [] };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const j = (x) => Response.json(x);
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") }); return j({ ok: true, result: { url: "https://w/", message_id: 900 } }); }
    if (url.includes("runpod.io")) { if ((init.method || "GET") !== "GET") b.pod.push(url); return runpodTaklit(url, init, []); }
    if (url.includes("oauth2")) return j({ access_token: "t" });
    if (url.includes("groq.com")) {
      const g = JSON.parse(init.body).messages.map((m) => m.content).join("\n"), acilis = g.includes('"acilislar"'), merak = g.includes("iki saniyenin üstünde okunacak");
      b.istekler.push(g);
      const x = merak ? { sozler: [MERAK] } : acilis ? { acilislar: b.acilislar(g) } : b.sahne(g);
      return x ? j({ choices: [{ message: { content: JSON.stringify(x) } }] }) : new Response("{}", { status: 500 });
    }
    if (url.includes("/channels")) return j({ items: [{ snippet: { title: "Kanal" }, statistics: { subscriberCount: 5, viewCount: 900, videoCount: b.videolar.length }, contentDetails: { relatedPlaylists: { uploads: "U" } } }] });
    if (url.includes("playlistItems")) return j({ items: b.videolar.map((v) => ({ contentDetails: { videoId: v.id } })) });
    if (url.includes("/videos?")) {
      const id = new URL(url).searchParams.get("id").split(",");
      return j({ items: b.videolar.filter((v) => id.includes(v.id)).map((v) => ({ id: v.id, snippet: { title: v.baslik, publishedAt: new Date(v.ts).toISOString() }, status: { privacyStatus: v.gizli ? "private" : "public" }, statistics: { viewCount: String(v.izlenme) } })) });
    }
    return j({});
  };
  return Object.assign(b, {
    dokun: async (data) => {
      let p;
      await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }) }), env, { waitUntil: (x) => (p = x) });
      await p;
    },
    zaman: () => worker.scheduled({}, env),
    json: (k) => JSON.parse(store.get(k) || "null"),
    son: () => tg.filter((m) => m.text).at(-1),
    tus: (ad, m = b.son()) => (m.reply_markup?.inline_keyboard || []).flat().find((t) => t.text.includes(ad))?.callback_data,
    metinler: (r) => tg.filter((m) => r.test(m.text || "")),
  });
}
async function saatle(is) {
  mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-30T14:00:00+03:00") });
  try { await is((ms) => mock.timers.setTime(Date.now() + ms)); } finally { mock.timers.reset(); }
}
const YAYINDA = () => ({
  videolar: [{ id: V, baslik: "Limandaki Sandık", ts: Date.now() - 6 * GUN, izlenme: 400 }],
  kv: {
    uretim_gecmis: [{ id: "g1", videoId: V, baslik: "Limandaki Sandık", tur: "short", durum: "yayinda", ts: Date.now() - 6 * GUN, usd: 0.4 }], "is_yedek:g1": isKur({ id: "g1", hazir_video: "x.mp4", asil_id: "g0", yayin_ani: 1 }),
    koc: { ts: Date.now(), hata: "", ders: "", videolar: { [V]: { izlenme: 400, terk: { ts: 1, kalan: 48, sahne: 1, bas: 0, son: 5, oran: 52 } } } },
  },
});

test("kuyruktaki videoya üç açılış yazılır; dokunulan yalnız ilk sahneyi değiştirir, pod açılmaz", () =>
  saatle(async () => {
    const b = kur({ kv: { uret_kuyruk: [isKur()] } });
    await b.dokun("/is abc123");
    await b.dokun(b.tus("Başka Açılış"));
    assert.match(b.istekler[0], /3\. Söz: Çünkü o saati torununa/);
    assert.match(b.son().text, /Şimdiki: “Yaşlı saatçi[\s\S]*1\.<\/b> “İhtiyarın elindeki[\s\S]*3\.<\/b> “Gün batmadan/);
    assert.deepEqual(b.json("uret_kuyruk")[0].seslendirmeler, SOZLER, "dokunmadan değişmez");
    const eskiTus = b.tus("✅ 2");
    await b.dokun(b.tus("✅ 1"));
    const [is] = b.json("uret_kuyruk");
    assert.deepEqual(is.seslendirmeler, [UC[0].soz, ...SOZLER.slice(1)]);
    assert.match(is.sahne_promptlari[0], /rope snaps and whips/);
    assert.deepEqual(is.sahne_promptlari.slice(1), isKur().sahne_promptlari.slice(1));
    assert.equal(b.json("uret_kuyruk").length, 1);
    await b.dokun(eskiTus); // öneriler eski senaryoya aitti
    assert.match(b.son().text, /bu önerilerden sonra değişmiş, dokunmadım/);
    assert.equal(b.json("uret_kuyruk")[0].seslendirmeler[0], UC[0].soz);
    assert.deepEqual(b.pod, []);
  }));

test("beylik, giriş gibi başlayan, uzun, sonunu söyleyen ve eskisiyle aynı açılış önerilmez; beğenilmeyen yeniden gelmez", () =>
  saatle(async () => {
    const kotu = ["Köyün kaderi bu limanda onun ellerindeydi artık.", "Bir gün yaşlı bir adam limana doğru yürümeye başladı.", "Halat koptu.", "Torununa söz verdiği saati yıllarca burada saklamıştı.", SOZLER[0]];
    const b = kur({ kv: { uret_kuyruk: [isKur()] }, acilislar: () => [...kotu.map((soz) => ({ soz, goruntu: UC[0].goruntu })), { soz: UC[0].soz, goruntu: "kısa" }, UC[1], UC[2]] });
    await b.dokun("/acilis yaz abc123");
    assert.deepEqual(b.json("acilis_oneri").abc123.liste.map((x) => x.soz), [UC[1].soz, UC[2].soz]);
    await b.dokun(b.tus("Başka Üç"));
    assert.match(b.istekler.at(-1), /Beğenilmeyen açılışlar, bunlara benzemesin: \["Bu iskelede/);
    assert.match(b.son().text, /başka bir açılış yazamadım/);
  }));

test("gerçekten yaşanmış olayda bilinmeyen sayı ve konuşma ekleyen açılış önerilmez, yazara yalnız bilinenler verilir", () =>
  saatle(async () => {
    const olay = GERCEK_OLAYLAR.find((x) => x.ad === "Bobbie");
    const uydurma = [{ soz: "Köpek tam 40 kurtla o gece tek başına boğuştu!", goruntu: UC[0].goruntu }, { soz: "Sahibi ona “sakın buradan ayrılma” diye bağırmıştı.", goruntu: UC[1].goruntu }];
    const b = kur({ kv: { uret_kuyruk: [isKur({ konu: olay.konu })] }, acilislar: () => [...uydurma, ...UC.slice(0, 2)] });
    await b.dokun("/acilis yaz abc123");
    assert.match(b.istekler[0], /GERÇEKTEN YAŞANDI[\s\S]*Altı ay sonra patileri aşınmış/);
    assert.match(b.son().text, /1\.<\/b> “İhtiyarın elindeki[\s\S]*2\.<\/b> “Bu iskelede/);
    assert.doesNotMatch(b.son().text, /kurtla|sakın buradan/);
  }));

test("ilk sahnede bırakılan video başka açılışla yeniden kuyruğa girer; eski kayıt ve video değişmez, aynı video iki kez eklenmez", () =>
  saatle(async (ilerlet) => {
    const b = kur(YAYINDA());
    await b.dokun(`/yt ${V}`);
    assert.equal(b.tus("Başka Açılışla Dene"), `/acilis yaz ${V}`);
    await b.dokun("/acilis");
    assert.match(b.son().text, /İlk sahnede bırakılanlar[\s\S]*1\.<\/b> Limandaki Sandık\n +👁 400, ilk sahnede yaklaşık %52/);
    await b.dokun(b.tus("1"));
    assert.match(b.son().text, /Üretimi yaklaşık \$0\.40/);
    const sec = b.tus("✅ 1");
    ilerlet(60000);
    await b.dokun(sec);
    const kuyruk = b.json("uret_kuyruk");
    assert.equal(kuyruk.length, 1);
    assert.deepEqual([kuyruk[0].seslendirmeler, kuyruk[0].hazir_video, kuyruk[0].asil_id, kuyruk[0].yayin_ani, kuyruk[0].baslik], [[UC[0].soz, ...SOZLER.slice(1)], undefined, undefined, undefined, "Limandaki Sandık"]);
    assert.notEqual(kuyruk[0].id, "g1");
    assert.deepEqual(b.json("is_yedek:g1").seslendirmeler, SOZLER);
    assert.deepEqual([b.json("acilis_deneme")[kuyruk[0].id].video, b.json("acilis_deneme")[kuyruk[0].id].eski], [V, SOZLER[0]]);
    ilerlet(120000);
    await b.dokun(sec);
    assert.match(b.son().text, /zaten deneniyor/);
    assert.equal(b.json("uret_kuyruk").length, 1);
    await b.dokun("/acilis");
    assert.match(b.son().text, /Açılışı tutmayan video yok[\s\S]*Denediklerin[\s\S]*⏳ sürüyor/);
    assert.deepEqual(b.pod, []);
  }));

test("sonu başta: kuyruktaki videoda açılır ve geri alınır; yayındakinin hikâyesi aynı senaryoyla, bir kez denenir", () =>
  saatle(async (ilerlet) => {
    const b = kur({ ...YAYINDA() });
    b.store.set("uret_kuyruk", JSON.stringify([isKur()]));
    await b.dokun("/acilis yaz abc123");
    await b.dokun(b.tus("Sonu Başta Göster"));
    assert.match(b.son().text, /SONU BAŞTA GÖRÜNECEK[\s\S]*⏪ “O zincir nereden çıktı\?”/);
    assert.deepEqual(b.json("uret_kuyruk"), [{ ...isKur(), sonu_basta: MERAK }], "senaryo değişmez");
    await b.dokun(b.tus("Baştan Başlasın"));
    assert.deepEqual(b.json("uret_kuyruk"), [isKur()]);
    await b.dokun(`/acilis yaz ${V}`);
    const dene = b.tus("Sonu Başta Göster");
    ilerlet(60000);
    await b.dokun(dene);
    const [, yeni] = b.json("uret_kuyruk");
    assert.deepEqual([yeni.seslendirmeler, yeni.sonu_basta, yeni.hazir_video, yeni.yayin_ani], [SOZLER, MERAK, undefined, undefined]);
    assert.deepEqual([b.json("acilis_deneme")[yeni.id].eski, b.json("acilis_deneme")[yeni.id].yeni], [SOZLER[0], `⏪ ${MERAK}`]);
    ilerlet(120000);
    await b.dokun(dene);
    assert.match(b.son().text, /zaten deneniyor/);
    assert.equal(b.json("uret_kuyruk").length, 2);
    for (const ek of [{ konusanlar: [{ kim: "a" }] }, { secim: { bolum: 1 } }, { seslendirmeler: SOZLER.slice(1) }]) {
      b.store.set("uret_kuyruk", JSON.stringify([isKur(ek)]));
      await b.dokun("/acilis basta abc123");
      assert.match(b.son().text, /konuşmalı, seçmeli ve üç sahneden kısa/);
      assert.equal(b.json("uret_kuyruk")[0].sonu_basta, undefined);
    }
    assert.deepEqual(b.pod, []);
  }));

test("yapay zekâ sahneyi yazamazsa kuyruğa bir şey girmez, ürün tanıtımı ve senaryosu silinen video söylenir", () =>
  saatle(async () => {
    const b = kur({ ...YAYINDA(), sahne: () => null });
    await b.dokun(`/acilis yaz ${V}`);
    await b.dokun(b.tus("✅ 1"));
    assert.match(b.son().text, /Kuyruğa bir şey eklemedim/);
    assert.deepEqual([b.json("uret_kuyruk"), b.json("acilis_deneme")], [null, null]);
    b.store.set("uret_kuyruk", JSON.stringify([isKur({ foto: { tanitim: true, ad: "Krem", tanim: "kavanoz" } })]));
    await b.dokun("/is abc123");
    assert.equal(b.tus("Başka Açılış"), undefined);
    await b.dokun("/acilis yaz abc123");
    assert.match(b.son().text, /Ürün tanıtımının sözleri/);
    b.store.delete("is_yedek:g1");
    await b.dokun(`/acilis yaz ${V}`);
    assert.match(b.son().text, /senaryosu artık saklanmıyor/);
  }));

test("üç gün sonra ilk sahneyi geçenler karşılaştırılır, sonuç bir kez söylenir; hiçbir video kendiliğinden gizlenmez", () =>
  saatle(async (ilerlet) => {
    const x = YAYINDA(), simdi = Date.now();
    x.videolar.push({ id: W, baslik: "Limandaki Sandık", ts: simdi - 2 * GUN, izlenme: 250 });
    x.kv.uretim_gecmis.push({ id: "yeni1a", videoId: W, baslik: "Limandaki Sandık", tur: "short", durum: "yayinda", ts: simdi - 2 * GUN });
    x.kv.koc.videolar[W] = { izlenme: 250, terk: { ts: 1, kalan: 71 } };
    x.kv.acilis_deneme = { yeni1a: { ts: simdi - 3 * GUN, video: V, baslik: "Limandaki Sandık", eski: SOZLER[0], yeni: UC[0].soz } };
    const b = kur(x);
    await b.zaman();
    assert.equal(b.metinler(/YENİ AÇILIŞ TUTTU/).length, 0, "üç gün dolmadı");
    ilerlet(1.5 * GUN);
    await b.zaman();
    const [m] = b.metinler(/YENİ AÇILIŞ TUTTU/);
    assert.match(m.text, /Yeni:<\/b> “İhtiyarın[\s\S]*ilk sahneyi geçenler %71 • 250 izlenme[\s\S]*Eski:<\/b> “Yaşlı saatçi[\s\S]*%48 • 400 izlenme/);
    assert.equal(b.tus("Tutmayanı Gizle", m), `+/yt_gizle ${V}`);
    assert.equal(b.json("acilis_deneme").yeni1a.durum, "yeni");
    ilerlet(GUN);
    await b.zaman();
    assert.equal(b.metinler(/YENİ AÇILIŞ TUTTU/).length, 1);
  }));

test("sonuç: küçük fark başa baştır; izleme raporu yoksa bir hafta beklenir", () => {
  assert.equal(acilisSonucu({ kalan: 60, izlenme: 1 }, { kalan: 57, izlenme: 900 }, 3), "esit");
  assert.equal(acilisSonucu({ kalan: 50, izlenme: 900 }, { kalan: 57, izlenme: 1 }, 3), "eski");
  assert.equal(acilisSonucu({ izlenme: 900 }, { kalan: 57, izlenme: 1 }, 4), "");
  assert.deepEqual([900, 300, 100].map((izlenme) => acilisSonucu({ izlenme }, { izlenme: 500 }, 7)), ["yeni", "esit", "eski"]);
});

test("liste: rapor varsa ilk sahnede bırakılanlar, yoksa geride kalanlar; denenen ve senaryosu eskiyen video girmez", () => {
  const simdi = Date.now(), v = (id, izlenme) => ({ id, baslik: id, ts: simdi - 6 * GUN, izlenme });
  const videolar = [v("a", 300), v("b", 310), v("c", 290), v("d", 305), v("e", 320), v("f", 20), v("g", 10)];
  const gecmis = videolar.map((x) => ({ id: `is_${x.id}`, videoId: x.id, ts: x.id === "g" ? simdi - 40 * GUN : x.ts }));
  assert.deepEqual(tutmayanlar({ videolar, koc: null, gecmis, deneme: {}, simdi }).map((x) => x.id), ["f"]);
  const koc = { videolar: { a: { terk: { sahne: 1, oran: 20 } }, b: { terk: { sahne: 1, oran: 45 } }, c: { terk: { sahne: 2, oran: 60 } }, d: { terk: { sahne: 1, oran: 50 } } } };
  assert.deepEqual(tutmayanlar({ videolar, koc, gecmis, deneme: { is_d: { video: "e" } }, simdi }).map((x) => x.id), ["b", "a"]);
});
