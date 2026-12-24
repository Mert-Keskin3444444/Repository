/**
 * Etkileşimli video: bölüm "A mı B mi" ikilemiyle biter, izleyicinin yorumları sonraki bölümü seçer (/secim, /oylar).
 *
 * Seçenekleri ve son cümleyi kod yerleştirir: ekranda okunan, açıklamada yazan ve ilk yorumda sorulan hep aynıdır.
 * Yorum metni yalnız SAYILIR, yapay zekâya gönderilmez. Pod açılmaz; bölüm kuyruğa girer, üretim Mert'in düğmesiyledir.
 */
const KAYIT = "secimler"; // [{ id, seri, bolum, fikir, tarz, karakter, anlatici, a, b, baslik, teklif }]
const SECENEK_HARF = 26; // son cümle 90 harf ve 13 kelime sınırına sığsın (cloudflare_worker.js SES_MAX_*)
const TEKLIF_BEKLEME = 24 * 3600000;
const TEKLIF_SONU = 14 * 24 * 3600000; // bu kadar gündür oysuz bölüm artık yoklanmaz
const EN_AZ_SURE = 15;

const oku = (o, k, v = null) => o.a.kvGet(o.env, k, v, "json");
const kisa = (x, n) => ([...String(x || "")].length > n ? `${[...String(x)].slice(0, n - 1).join("")}…` : String(x || ""));
const de = (o, metin, tuslar = [], messageId = o.messageId) => o.a.tgRender(o.env.TELEGRAM_BOT_TOKEN, o.chatId, messageId, metin, { inline_keyboard: tuslar });
const MENU = [{ text: "🗳 Oylar", callback_data: "/oylar" }, { text: "⬅ Video Menüsü", callback_data: "/kat_video" }];

// ───────── Metinler ─────────
export const secimKonusu = (konu, s) =>
  `${konu}\n\nBu ETKİLEŞİMLİ bir dizinin ${s.bolum}. bölümü. Hikâye ÇÖZÜLMEDEN, kahramanın iki yol arasında kaldığı en gerilimli anda biter. ` +
  `Yollar: A) ${s.a} B) ${s.b}. Son sahnede iki yolun nesnesi de kadrajda görünür, kahraman ikisi arasında kalmış ama hareket hâlindedir, hiçbirini seçmez; kurgudaki "final" bu ikilemdir. Başlık merakı bu seçime bağlasın.` +
  (s.hafiza
    ? `\nÖNCEKİ BÖLÜM: ${s.hafiza.ozet}${s.hafiza.son ? ` Son karesi: ${s.hafiza.son}` : ""}\nBu bölüm o anın hemen devamıdır: ilk sahnede kahraman seçilen yolu (${s.hafiza.secilen}) uygularken görünür, ilk söz de bunu duyurur; olmuş olay tekrarlanmaz.` +
      (s.hafiza.dunya ? `\nÖnceki dunya: "${s.hafiza.dunya}". Vakit, hava ve ışık aynı kalsın. Hikâye aynı yerde sürüyorsa bu tarifi aynen kullan, yalnız olayın değiştirdiği nesnenin yeni hâlini yaz; kahraman başka yere geçtiyse orayı aynı vakitte ve havada tarif et.` : "") +
      (s.hafiza.ikinci ? `\nÖnceki ikinci kişi: "${s.hafiza.ikinci}". Bu bölümde de görünürse adı ve tarifi aynen bu olsun.` : "")
    : "");

/** Bitmiş bölümün sonrakine devrettiği hafıza. Yeniden yazılmış olabileceği için işin kendisinden okunur. */
export function bolumHafizasi(s, is, h) {
  const cumleler = (is?.seslendirmeler || []).slice(0, -1); // son cümle "Karar senin..." sorusudur
  // Uzun bölümde ortası düşer: amacı kuran ilk cümle ile bittiği an hep kalır.
  while (cumleler.length > 2 && cumleler.join(" ").length > 340) cumleler.splice(1, 1);
  const sozler = cumleler.join(" ");
  // Son sahnenin düzeni: "kahraman. dünya. (Second character: ...) eylem ... stil."; başka yerde geçiyorsa dünya yerine o yerin cümlesi.
  const sil = (metin, bas) => (bas && metin.startsWith(bas) ? metin.slice(bas.length).replace(/^[.\s]+/, "") : "");
  const sahne = sil(String(is?.sahne_promptlari?.at(-1) || ""), is?.karakter);
  const [, yer = ""] = sahne.match(/^((?:Inside|Elsewhere)\b[^.]*\.)\s/) || [];
  const ikinci = (is?.sahne_promptlari || []).map((x) => String(x).match(/\bSecond character:\s*(.+?)[.!?](?=\s|$)/)?.[1]).filter(Boolean).at(-1) || "";
  const eylem = sil(sahne, yer || is?.dunya).replace(/^Second character:.*?[.!?]\s+/, "").split(/(?<=[.!?])\s/)[0];
  const once = is?.secim?.hafiza;
  return {
    ozet: kisa(`${once ? `(Daha önce: ${kisa(once.ozet.replace(/^\(Daha önce: .*?\) /, ""), 160)}) ` : ""}${sozler || s.fikir}`, 520),
    son: kisa([yer, eylem].filter(Boolean).join(" "), 260),
    dunya: is?.dunya || "",
    ikinci: kisa(ikinci || once?.ikinci || "", 220),
    secilen: s[h],
  };
}

/** Senaryosu yazılmış işe A/B sorusunu yerleştirir. */
export function secimUygula(is, s) {
  const seslendirmeler = [...is.seslendirmeler];
  seslendirmeler[seslendirmeler.length - 1] = `Karar senin: A, ${s.a}. B, ${s.b}.`;
  const ek = s.bolum > 1 ? ` | Bölüm ${s.bolum}` : "";
  // İlk bölüm yeniden yazılınca kahraman da değişebilir: dizi, videoda gerçekten görünen kahramanla sürer.
  const karakter = s.bolum > 1 ? s.karakter : is.karakter || s.karakter;
  return {
    ...is,
    seslendirmeler,
    anlatici: s.anlatici || is.anlatici, // dizinin sesi bölümden bölüme değişmez
    baslik: `${kisa(is.baslik.replace(/ \| Bölüm \d+$/, ""), 95 - ek.length)}${ek}`,
    aciklama: `${s.oylandi ? `Geçen bölümün sonunu siz seçtiniz: ${s.oylandi}.\n\n` : ""}${is.aciklama}\n\nSonraki bölümü siz seçiyorsunuz, yoruma A ya da B yazın:\nA: ${s.a}\nB: ${s.b}`,
    ilk_yorum: `Sizce ne yapsın? A: ${s.a}. B: ${s.b}. Harfini yaz, en çok oy alan sonraki bölüm olacak.`,
    secim: { seri: s.seri, bolum: s.bolum, a: s.a, b: s.b, ...(s.oylandi ? { oylandi: s.oylandi } : {}), ...(karakter ? { karakter } : {}), ...(s.anlatici ? { anlatici: s.anlatici } : {}), ...(s.hafiza ? { hafiza: s.hafiza } : {}) },
  };
}

// ───────── Bölüm yazma ─────────
const KURALLAR =
  "Gerçek kişi, marka, telifli karakter, ekranda okunması gereken yazı ve uydurma bilgi olmasın; iki yol da o mekânda duran, gözle görülen bir şeye bağlı olsun (kapı, halat, kayık gibi), kahramanın kendi bedeniyle yapılabilsin, eşit derecede çekici olsun ve hikâyeyi bambaşka yere götürsün.";
const ALANLAR =
  '"fikir": 15-35 kelimelik tek Türkçe cümle (belirli kahraman, belirli mekân ve günün vakti, somut amaç, görünür engel ve sonunda iki yol arasında kalış), ' +
  `"a" ve "b": kahramanın yapabileceği iki zıt şey; her biri 2-4 kelime, en çok ${SECENEK_HARF} harf, küçük harfle başlayan ve "-sın/-sin" ile biten dilek ("kapıyı açsın", "geri dönsün")`;

function planDogrula(o, p) {
  const temiz = (x) => o.a.tekSatir(x).replace(/[.!?]+$/, "");
  const sec = (x) => temiz(x).replace(/^\p{Lu}/u, (h) => h.toLocaleLowerCase("tr"));
  const [fikir, a, b] = [temiz(p?.fikir).slice(0, 400), sec(p?.a), sec(p?.b)];
  const olur = (x) => x.length >= 4 && x.length <= SECENEK_HARF && x.split(" ").length <= 4 && /s[ıiuü]n$/u.test(x);
  return fikir.split(" ").length >= 8 && olur(a) && olur(b) && a !== b ? { fikir: `${fikir}.`, a, b, tarz: o.a.tekSatir(p?.tarz).toLowerCase() } : null;
}

const sor = (o, istek, butce, ek = () => true) =>
  o.a.groqJson(
    o.env,
    "İzleyicinin yön verdiği kısa dizi videolar yazan bir senaristsin. Türkçen kusursuz ve doğaldır. SADECE geçerli JSON döndür.",
    istek,
    // Hemen ardından yazılan senaryo 120b'nin dakikalık 8000 token hakkının tamamını, denetimi de qwen'inkini ister: plan 20b ile kurulur.
    { maxTokens: 900, temperature: 1, butce, modeller: ["openai/gpt-oss-20b", "qwen/qwen3.8-27b", "openai/gpt-oss-120b"], gecerli: (p) => { const s = planDogrula(o, p); return s && ek(s) ? s : null; } }
  );

/** Planı (konu + iki yol) senaryoya çevirip kuyruğa yazar. Yazılamazsa plan saklanır, düğme aynı planla yeniden dener. */
async function bolumYaz(o, s, butce) {
  const { env, a } = o;
  if ((await a.kuyrukOku(env)).length >= 30) return de(o, "⚠️ Kuyruk dolu (30 iş). Önce birkaçını üret veya sil.", [MENU]);
  await de(o, `⏳ ${s.bolum}. bölümün senaryosu yazılıyor...\n🎬 ${s.fikir}\n🅰️ ${s.a}\n🅱️ ${s.b}`);
  const kayitli = await a.sihirbazAyar(env);
  const sure = Math.max(EN_AZ_SURE, kayitli.sure);
  const ayar = { ...kayitli, sure, sahne: Math.ceil(sure / 5), ...(s.karakter ? { karakter: s.karakter } : {}) };
  const paket = await a.uretimPaketi(env, secimKonusu(s.fikir, s), s.tarz, ayar, butce);
  if (!paket) {
    const k = Date.now().toString(36);
    await env.CHAT_MEMORY.put(`secim_plan:${k}`, JSON.stringify(s), { expirationTtl: 86400 });
    return de(o, `⚠️ Senaryo şu an tamamlanamadı, kuyruğa EKLENMEDİ.\n🎬 ${s.fikir}`, [[{ text: "🔄 Tekrar Dene", callback_data: `/secim_yaz ${k}` }], MENU]);
  }
  const seri = s.seri || Date.now().toString(36);
  const is = secimUygula(a.isKur(s.fikir, s.tarz, ayar, paket), { ...s, seri, karakter: s.karakter || paket.karakter });
  const kuyruk = await a.kuyrukOku(env);
  if (kuyruk.length >= 30) throw new Error("Kuyruk dolu (30 iş). Önce birkaçını üret veya sil.");
  await env.CHAT_MEMORY.put("uret_kuyruk", JSON.stringify([...kuyruk, is]));
  const liste = await oku(o, KAYIT, []);
  // Kuyruktan silinip yeniden yazılan bölümün eski satırı kalmasın.
  const kalan = liste.filter((x) => x.seri !== seri || x.bolum < s.bolum);
  kalan.push({ id: is.id, seri, bolum: s.bolum, fikir: s.fikir, tarz: is.tarz, karakter: is.secim.karakter, anlatici: is.anlatici, a: s.a, b: s.b, baslik: is.baslik });
  await env.CHAT_MEMORY.put(KAYIT, JSON.stringify(kalan.slice(-60)));
  if (!s.onceki) await a.konuHatirla(env, await a.konuHafizasi(env), [s.fikir]);
  return de(
    o,
    `✅ ETKİLEŞİMLİ BÖLÜM KUYRUĞA EKLENDİ (sıra ${kuyruk.length + 1})\n📌 ${is.baslik}\n${s.bolum}. bölüm • ${is.sure} sn • ${is.cozunurluk}\n\n🎯 ${s.fikir}\n\n🅰️ ${s.a}\n🅱️ ${s.b}\n\n🎙 ${is.seslendirmeler.join(" ")}\n\n` +
      "Yayınlanınca yorumlardaki A ve B'leri sayarım; ertesi gün sonucu ve sonraki bölüm düğmesini gönderirim." +
      (paket.kusurlar?.length ? `\n\n⚠️ ${paket.kusurlar.join(", ")}` : ""),
    [[{ text: "▶️ Podu Aç ve Üret", callback_data: "/uret_baslat" }], [{ text: "✏️ Aç ve Düzenle", callback_data: `/is ${is.id}` }, { text: "🗑 Sil", callback_data: `/uret_sil ${is.id}` }], [{ text: "📋 Kuyruk", callback_data: "/kuyruk" }, { text: "🗳 Oylar", callback_data: "/oylar" }]]
  );
}

/** Yeni etkileşimli dizi. konu boşsa hikâyeye kendi karar verir. */
export async function secimBaslat(o, konu = "", butce = 27000) {
  const bitis = Date.now() + butce;
  await de(o, `⏳ İki yola ayrılan bir hikâye kuruluyor...${konu ? `\n🎬 ${kisa(konu, 300)}` : ""}`);
  const { gecmis, dizin } = await o.a.konuHafizasi(o.env);
  const tarzlar = Object.entries(o.a.TARZLAR).filter(([k]) => k !== "fener");
  const s = await sor(
    o,
    `${konu ? `Mert'in konusu (ayrıntılarına aynen uy): "${konu.slice(0, 1200)}"` : "Türk izleyiciyi ilk saniyede yakalayacak yepyeni bir hikâye bul."}\n` +
      `İzleyicinin yorumla yön vereceği dizinin 1. bölümünü kur. ${KURALLAR} ${o.a.KONU_OLCUSU}\nTarz anahtarları:\n${tarzlar.map(([k, t]) => `- ${k}: ${t.yon}`).join("\n")}\n` +
      `${konu ? "" : `Şu eski konulara benzemesin:\n${gecmis.slice(-15).join("\n") || "-"}\n`}\nJSON: {${ALANLAR}, "tarz": anahtarlardan hikâyeye en uygunu}`,
    7000,
    (p) => Boolean(konu) || o.a.konuYeni(dizin, p.fikir)
  );
  if (!s) return de(o, `⚠️ Yapay zekâ şu an iki yollu bir hikâye kuramadı.${konu ? `\n🎬 ${kisa(konu, 300)}\nBirazdan aynı isteği yeniden yaz.` : ""}`, [[{ text: konu ? "🎲 Konuyu Sen Seç" : "🔄 Tekrar Dene", callback_data: "/secim" }], MENU]);
  return bolumYaz(o, { ...s, tarz: tarzlar.some(([k]) => k === s.tarz) ? s.tarz : "", bolum: 1 }, bitis - Date.now());
}

// ───────── Oylar ─────────
// Telefonda çoğu yorum Türkçe harfsiz yazılır: "kapiyi acsin".
const sade = (x) => x.toLocaleLowerCase("tr").replace(/[çğıöşüâîû]/g, (h) => "cgiosuaiu"["çğıöşüâîû".indexOf(h)]);

/** Yorum seçeneğin kendisini mi söylüyor: "kapıyı açsın", "kapıyı açmalı", "kapiyi ac". Olumsuzu ("kapıyı açmasın") oy değildir. */
function secenekGecer(yorum, secenek) {
  const [y, s] = [sade(yorum), sade(secenek)];
  if (y.includes(s)) return true;
  const sozler = y.match(/\p{L}+/gu) || [];
  const adlar = s.split(" ");
  const fiil = adlar.pop().replace(/s[iu]n$/, "");
  const belirgin = adlar.filter((x) => x.length > 2);
  if (!belirgin.length || !belirgin.every((x) => sozler.some((w) => w.startsWith(x.slice(0, 4))))) return false;
  return sozler.some((w) => w.startsWith(fiil) && /^(?:|s[iu]n|m[ae]l[iı]|m[ae]k|[iu]n|[iae]r|s[ae]|s[ae]yd[iı]|[iu]yor)$/.test(w.slice(fiil.length)));
}

/** Bir yorumun oyu: "A", "B" ya da "" (oy değil veya kararsız). */
export function yorumOyu(metin, { a, b }) {
  // "A çok güzel olmuş", "a harika": baştaki A şaşırma sözüdür, oy değil.
  const m = String(metin || "").replace(/\uFE0F/g, "").trim().replace(/^a[\s,!]+(?=(?:çok|ne|bu|şu|ama|niye|neden|nasıl|harika|süper|güzel|muhteşem|mükemmel|efsane|gerçekten|inanmıyorum|yazık|helal|bravo|evet|hayır)(?!\p{L}))/iu, "");
  const k = m.toLocaleLowerCase("tr");
  const harfler = new Set([...m.matchAll(/🅰|🅱|(?<![\p{L}\p{N}'’])[AB](?![\p{L}\p{N}])/gu)].map(([x]) => ({ "🅰": "A", "🅱": "B" })[x] || x));
  const bas = k.match(/^[^\p{L}\p{N}]*([ab])(?![\p{L}\p{N}])/u);
  if (bas) harfler.add(bas[1].toUpperCase());
  // "bence b", "oyum a'ya": küçük harf yalnız oy bildiren sözcükten sonra oydur ("ya bu ne a" değil).
  const soz = k.match(/(?<!\p{L})(?:bence|oyum|cevap|cevabım|seçimim|seçenek|kesinlikle|tabi+ ki)\s*:?\s*([ab])(?![\p{L}\p{N}])/u);
  if (soz) harfler.add(soz[1].toUpperCase());
  if (!harfler.size) for (const [h, x] of [["A", a], ["B", b]]) if (secenekGecer(m, x)) harfler.add(h);
  return harfler.size === 1 ? [...harfler][0] : "";
}

/** Yorumları sayar: { A, B, hata }. Kişi başına tek oy (en yenisi), kanalın kendi yorumu sayılmaz. */
export async function oySay(token, videoId, s) {
  const oylar = new Map();
  let sayfa = "";
  for (let i = 0; i < 5; i++) {
    const r = await fetch(`https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&videoId=${encodeURIComponent(videoId)}&order=time&textFormat=plainText&maxResults=100${sayfa}`, {
      signal: AbortSignal.timeout(8000),
      headers: { Authorization: `Bearer ${token}` },
    }).then((x) => x.json()).catch((h) => ({ error: { message: String(h?.message || h) } }));
    if (r?.error) return { A: 0, B: 0, hata: r.error.message || "yorumlar okunamadı" };
    for (const y of r.items || []) {
      const x = y.snippet?.topLevelComment?.snippet;
      const kisi = x?.authorChannelId?.value || y.id;
      if (!x || kisi === y.snippet.channelId || oylar.has(kisi)) continue;
      const oy = yorumOyu(x.textOriginal ?? x.textDisplay, s);
      if (oy) oylar.set(kisi, oy);
    }
    if (!r.nextPageToken) break;
    sayfa = `&pageToken=${encodeURIComponent(r.nextPageToken)}`;
  }
  const A = [...oylar.values()].filter((x) => x === "A").length;
  return { A, B: oylar.size - A, hata: "" };
}

export const kazanan = (oy) => (oy.A > oy.B ? "a" : oy.B > oy.A ? "b" : "");
const sonucMetni = (s, oy) => {
  const cizgi = (n) => "▰".repeat(oy.A + oy.B ? Math.round((8 * n) / (oy.A + oy.B)) : 0).padEnd(8, "▱");
  return `📌 ${kisa(s.baslik, 90)}\n🅰️ ${cizgi(oy.A)} ${oy.A} • ${s.a}\n🅱️ ${cizgi(oy.B)} ${oy.B} • ${s.b}`;
};
/** Kazanan varsa tek düğme; berabere veya oysuzsa kararı Mert verir. on: "+" ise ekran yeni mesaj açar. */
function devamDugmeleri(s, oy, on = "") {
  const w = kazanan(oy);
  const d = (h) => ({ text: `➡️ ${s.bolum + 1}. bölüm: ${h.toUpperCase()}, ${s[h]}`, callback_data: `${on}/secim_devam ${s.id} ${h}` });
  return w ? [[d(w)]] : [[d("a")], [d("b")]];
}

/** Devamı olmayan bölümler ve YouTube kayıtları. Yüklemesi yinelenen iş başlığından bulunur. Devamı kuyruktan silinen veya üretilemeyen bölüm yeniden açılır. */
export async function acikSecimler(o) {
  const [liste, gecmis, kuyruk] = await Promise.all([oku(o, KAYIT, []), oku(o, "uretim_gecmis", []), o.a.kuyrukOku(o.env)]);
  const ayni = (s) => (x) => x.id === s.id || x.baslik === s.baslik;
  const kuyrukta = (s) => kuyruk.some(ayni(s));
  const yasayan = liste.filter((s) => kuyrukta(s) || gecmis.some((x) => x.durum !== "hata" && ayni(s)(x)));
  return yasayan
    .filter((s) => !yasayan.some((x) => x.seri === s.seri && x.bolum > s.bolum))
    .map((s) => ({ s, k: gecmis.find((x) => x.id === s.id && x.videoId) || gecmis.find((x) => x.videoId && x.baslik === s.baslik) || null }))
    .filter(({ s, k }) => k || kuyrukta(s));
}

async function oylarEkrani(o) {
  const acik = (await acikSecimler(o)).reverse();
  const yayinda = acik.filter((x) => x.k?.durum === "yayinda").slice(0, 5);
  const satirlar = ["🗳 İZLEYİCİ OYLARI"];
  const tuslar = [];
  const token = yayinda.length ? await o.a.ytAccessToken(o.env) : null;
  if (yayinda.length && !token) satirlar.push("", "⚠️ YouTube bağlantısı yenilenemedi, oylar okunamadı.");
  else {
    const oylar = await Promise.all(yayinda.map((x) => oySay(token, x.k.videoId, x.s)));
    yayinda.forEach(({ s }, i) => {
      satirlar.push("", sonucMetni(s, oylar[i]), ...(oylar[i].hata ? [`⚠️ Yorumlar okunamadı: ${kisa(oylar[i].hata, 150)}`] : kazanan(oylar[i]) ? [] : [oylar[i].A ? "Berabere, kararı sen ver." : "Henüz oy yok; beklemek istemezsen kararı sen ver."]));
      if (!oylar[i].hata) tuslar.push(...devamDugmeleri(s, oylar[i]));
    });
  }
  const bekleyen = acik.length - acik.filter((x) => x.k?.durum === "yayinda").length;
  if (bekleyen) satirlar.push("", `⏳ ${bekleyen} etkileşimli bölüm henüz yayında değil.`);
  if (!acik.length) satirlar.push("", "Oylamada bölüm yok. Yeni bir etkileşimli dizi başlatabilirsin.");
  await de(o, satirlar.join("\n"), [...tuslar, [{ text: "🅰️🅱️ Yeni Dizi Başlat", callback_data: "/secim" }], [{ text: "🔄 Yenile", callback_data: "/oylar" }, { text: "🏠 Ana Ekran", callback_data: "/panel" }]]);
}

async function devamYaz(o, id, h) {
  const bitis = Date.now() + 27000;
  const x = (await acikSecimler(o)).find((y) => y.s.id === id);
  if (!x || !["a", "b"].includes(h)) return de(o, "Bu bölümün devamı zaten yazıldı ya da kaydı kalmadı.", [MENU]);
  const { s, k } = x;
  const is = (await o.a.kuyrukOku(o.env)).find((y) => y.id === s.id) || (await oku(o, `is_yedek:${k?.id || s.id}`));
  const hafiza = bolumHafizasi(s, is, h);
  const karakter = is?.karakter || s.karakter;
  await de(o, `⏳ ${s.bolum + 1}. bölüm kuruluyor: ${s[h]}...`);
  // "Siz seçtiniz" yalnız gerçekten oylandıysa yazılır.
  const token = k?.durum === "yayinda" ? await o.a.ytAccessToken(o.env) : null;
  const oy = token ? await oySay(token, k.videoId, s) : { A: 0, B: 0 };
  const yeni = await sor(
    o,
    `İzleyicinin yön verdiği dizinin ${s.bolum}. bölümü: ${s.fikir}\nAnlatılanlar: ${hafiza.ozet}\n${karakter ? `Değişmeyen kahraman (İngilizce tarif): ${karakter}\n` : ""}${hafiza.dunya ? `Bölümün geçtiği yer, vakit ve hava (İngilizce): ${hafiza.dunya}\n` : ""}${hafiza.ikinci ? `İkinci kişi (İngilizce): ${hafiza.ikinci}\n` : ""}` +
      `Sorulan yollar: A) ${s.a} B) ${s.b}. Seçilen yol: ${s[h]}.\n${s.bolum + 1}. bölümü yaz: önceki bölümün bittiği andan sürsün; aynı kahraman, aynı vakit ve hava, seçilen yolun doğrudan sonucu, yeni bir engel ve önceki ikisine benzemeyen yepyeni bir ikilem. Kahramanın amacı unutulmasın, anlatılanlarla çelişme. ${KURALLAR} ${o.a.KONU_OLCUSU}\n\nJSON: {${ALANLAR}}`,
    7000,
    (p) => ![s.a, s.b].some((y) => y === p.a || y === p.b)
  );
  if (!yeni) return de(o, "⚠️ Yapay zekâ şu an sonraki bölümü kuramadı.", [[{ text: "🔄 Tekrar Dene", callback_data: `/secim_devam ${id} ${h}` }], MENU]);
  return bolumYaz(o, { ...yeni, tarz: s.tarz, karakter, anlatici: is?.anlatici || s.anlatici, seri: s.seri, bolum: s.bolum + 1, hafiza, onceki: s.id, oylandi: kazanan(oy) === h ? s[h] : "" }, bitis - Date.now());
}

/** Etkileşimli video komutuysa çalıştırıp true döner. */
export async function secimKomutu(cmd, parts, o) {
  if (!["/secim", "/secim_yaz", "/secim_devam", "/oylar"].includes(cmd)) return false;
  if (cmd === "/oylar") {
    await oylarEkrani(o);
    return true;
  }
  // Uzun iş tek mesajda ilerlesin: düğmeden gelmediyse önce kart açılır.
  const kart = o.messageId || (await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: "🅰️🅱️ Hazırlanıyor..." }))?.result?.message_id;
  const k = { ...o, messageId: kart };
  if (cmd === "/secim") await secimBaslat(k, parts.slice(1).join(" ").trim());
  else if (cmd === "/secim_devam") await devamYaz(k, parts[1], parts[2]);
  else {
    const plan = await oku(o, `secim_plan:${parts[1]}`);
    if (!plan) await de(k, "Bu denemenin süresi doldu.", [MENU]);
    else if (plan.onceki && !(await acikSecimler(o)).some((x) => x.s.id === plan.onceki)) await de(k, "Bu bölümün devamı zaten yazıldı.", [MENU]);
    else {
      await o.env.CHAT_MEMORY.delete(`secim_plan:${parts[1]}`).catch(() => {});
      await bolumYaz(k, plan, 24000);
    }
  }
  return true;
}

/** Yayından bir gün sonra sonucu bir kez bildirir; sonraki bölümü yalnız düğmeyle yazar. gecmis[].ts üretimin bittiği andır. */
export async function secimZamanlayici(o) {
  const yas = (k) => Date.now() - k.ts;
  const bekleyen = (await acikSecimler(o)).filter(({ s, k }) => !s.teklif && k?.durum === "yayinda" && yas(k) > TEKLIF_BEKLEME && yas(k) < TEKLIF_SONU);
  if (!bekleyen.length) return;
  // Her çalışmada sıradaki üçü yoklanır: oy almayan bölümler ötekilerin yerini tutmasın.
  const bas = (Math.floor(Date.now() / (15 * 60000)) * 3) % bekleyen.length;
  const hazir = [...bekleyen.slice(bas), ...bekleyen.slice(0, bas)].slice(0, 3);
  const token = await o.a.ytAccessToken(o.env);
  if (!token) return;
  for (const { s, k } of hazir) {
    const oy = await oySay(token, k.videoId, s);
    if (oy.hata || !(oy.A + oy.B)) continue; // oy gelene kadar rahatsız etme; ekran /oylar'da hep açık
    const liste = await oku(o, KAYIT, []);
    await o.env.CHAT_MEMORY.put(KAYIT, JSON.stringify(liste.map((x) => (x.id === s.id ? { ...x, teklif: true } : x))));
    await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: `🗳 İZLEYİCİ SEÇTİ\n${sonucMetni(s, oy)}${kazanan(oy) ? "" : "\nBerabere, kararı sen ver."}`, reply_markup: { inline_keyboard: devamDugmeleri(s, oy, "+") } });
  }
}
