// Botun ders defteri: ekibin bu kodda öğrendikleri. Her kusur türünün kuralı ve kısa bir örneği var; yapay zekâya yalnız önündeki işi
// ilgilendirenler gider, çünkü istemin boyu sınırlıdır. Botun kendi başarılı onarımları da git geçmişinden okunup örnek olur: her başarısı sonrakine ders.
import { spawnSync } from "node:child_process";

/** is: hangi işte geçerli; ekli: bu türün onarımında eklenen kod (botun kendi eski onarımlarından benzeri bununla bulunur); kural ve ornek: ekibin bilgisi. */
const DERSLER = [
  {
    is: /reading '|of undefined|of null|is not iterable|Cannot destructure/, ekli: /\?\.|\|\||\?\?/g,
    kural: "Old records and failed external answers miss fields. Guard exactly where the missing value is first read: x?.y, (list || []), y || \"short Turkish fallback\". Keep the record on the screen.",
    ornek: "- s.push(kisa(k.konu.trim(), 90));\n+ s.push(kisa((k.konu || \"Adsız iş\").trim(), 90));",
  },
  {
    is: /is not a function|is not iterable|\[object Promise/, ekli: /\bawait\b/g,
    kural: "\"x.find is not a function\" on something read from storage means a missing await where x was read, one or more lines above the failing line: oku, kvGet, kuyrukOku, gecmisOku and yt all return promises. Fix that line, not the failing one.",
    ornek: "- link_preview_options: { url: resimAdresi(o.env, ONIZLEME) },\n+ link_preview_options: { url: await resimAdresi(o.env, ONIZLEME) },",
  },
  { is: /is not defined/, ekli: null, kural: "\"is not defined\" is a wrong or renamed name: find the real name in the same function and use it. Do not declare a new variable to silence it." },
  {
    is: /can't parse entities|kaçırılmamış|etiket/, ekli: /\be\(/g,
    kural: "Screens are sent as HTML: every text that comes from data goes through e(). Shorten first, escape last: e(kisa(x, n)). Check every ${...} of that screen: the unescaped one is a title, name, topic or note without e().",
    ornek: "- s.push(`📺 ${kisa(h.ad, 40)}`);\n+ s.push(`📺 ${e(kisa(h.ad, 40))}`);",
  },
  { is: /BUTTON|keyboard|düğme/i, ekli: /slice\(|kisa\(/g, kural: "A button's command may hold at most 64 bytes and a Turkish letter takes 2: put the record's id in it, not its title. A button needs a non-empty label." },
  {
    is: /\bNaN\b/, ekli: /\|\| 0|\?\?|isFinite|Number\(|\.filter\(/g,
    kural: "NaN or undefined on a screen comes from arithmetic or text built with a missing field. Guard the value where it is read. If the result cannot be known, leave that part of the sentence out instead of showing 0 as if it were real.",
    ornek: "- s.push(`${say(k.dk / k.sahneler)} dakika/sahne`);\n+ if (k.dk > 0 && k.sahneler > 0) s.push(`${say(k.dk / k.sahneler)} dakika/sahne`);",
  },
  { is: /\bsaat|tarih|\bgün\b|geri\b|ileri\b/i, ekli: /tarih\(|gun\(|saatDk\(|ist\(/g, kural: "Times on screens are Istanbul time (UTC+3). toISOString() and getUTCHours() of a plain date are 3 hours behind: use the helpers tarih(ts), gun(ts), saatDk(ts)." },
  { is: /toplam|hepsi|bütün|süre|dakika|ücret|para|tahmin/i, ekli: /topla\(|reduce\(/g, kural: "A total must cover the whole list: topla(list, fn), not list[0]. Check what the list was filtered by before it was summed." },
  { is: /sıra|numara|kaçıncı|sıfırdan/i, ekli: /\+ 1/g, kural: "Lists shown to the owner start at 1, array indexes at 0; with pages the offset p * N is added too." },
  { is: /büyük harf|küçük harf|arama|bulam/i, ekli: /toLocaleLowerCase/g, kural: "Turkish text is compared after toLocaleLowerCase(\"tr\"): plain toLowerCase breaks İ and I." },
];
const HATA_TURU = /^\w*(?:Error|Reddi|Kusuru): /; // hata mesajında geçen "süre" gibi sözler ekran şikâyeti değildir
const dersleri = (soz) => DERSLER.slice(0, HATA_TURU.test(soz) ? 6 : undefined).filter((d) => d.is.test(soz)).slice(0, 2);

const BOTUN_IMZASI = "Mert Engine Bot";
const satirlar = (govde, im) => govde.split("\n").filter((x) => x[0] === im && x.trim().length > 1).map((x) => x.slice(1).trim());
/** Botun yayında kalan küçük onarımları: [{ dosya, cikan, eklenen }], en yenisi önce. Geçmiş okunamazsa boştur. */
export function kendiOnarimlari(depo, sayi = 60) {
  const s = spawnSync("git", ["log", "--no-merges", `--author=${BOTUN_IMZASI}`, "-n", String(sayi), "--format=%x01%H%x02%b%x03", "-p", "-U0", "--no-color", "--no-ext-diff", "--", "video/telegram/*.js"], { cwd: depo, encoding: "utf8", maxBuffer: 1 << 28 });
  if (s.status !== 0) return [];
  const isler = s.stdout.split("\x01").slice(1).map((k) => { const [bas, fark = ""] = k.split("\x03"), [kimlik, govde = ""] = bas.split("\x02"); return { kimlik, govde, fark }; });
  const geri = new Set(); // en yeniden eskiye: geri alınması da geri alınan onarım yayındadır
  for (const x of isler) if (!geri.has(x.kimlik)) for (const k of x.govde.match(/(?<=This reverts commit )\w{7,40}/g) || []) geri.add(k);
  return isler.filter((x) => !geri.has(x.kimlik) && !/This reverts commit/.test(x.govde)).flatMap(({ fark }) =>
    fark.split(/^diff --git .*$/m).slice(1).flatMap((d) => {
      const dosya = d.match(/^\+\+\+ b\/.*\/([\w-]+\.js)$/m)?.[1], govde = d.slice(d.indexOf("\n@@") + 1).replace(/^@@.*$/gm, "");
      const cikan = satirlar(govde, "-"), eklenen = satirlar(govde, "+");
      return dosya && cikan.length && cikan.length + eklenen.length <= 10 ? [{ dosya, cikan, eklenen }] : [];
    })
  );
}
const sayisi = (dizi, desen) => dizi.reduce((n, s) => n + (s.match(desen) || []).length, 0);

/** İşin dersleri, istemin parçası olarak. soz: "TypeError: ..." ya da şikâyet; kendi: kendiOnarimlari'nın listesi; harf: ayrılan yer. */
export function dersYazisi(soz, kendi = [], harf = 1500) {
  const dersler = dersleri(soz);
  if (!dersler.length) return "";
  const satir = dersler.map((d) => `- ${d.kural}${d.ornek ? `\nExample:\n${d.ornek}` : ""}`);
  const benzer = kendi.find((x) => dersler.some((d) => d.ekli && sayisi(x.eklenen, d.ekli) > sayisi(x.cikan, d.ekli)));
  if (benzer) satir.push(`Your own earlier fix that worked (${benzer.dosya}):\n${[...benzer.cikan.map((s) => `- ${s}`), ...benzer.eklenen.map((s) => `+ ${s}`)].join("\n")}`);
  while (satir.length && satir.join("\n").length > harf) satir.pop();
  return satir.length ? `WHAT THE TEAM LEARNED IN THIS CODE:\n${satir.join("\n")}` : "";
}

/** Aynı işin önceki gecelerde neden olmadığı: aynı yol yeniden denenmesin. */
export const eskiNedenler = (nedenler = []) => (nedenler.length ? `ON EARLIER DAYS THIS JOB FAILED BECAUSE (take another way):\n${[...new Set(nedenler.map((x) => `- ${String(x).replace(/\s+/g, " ").slice(0, 250)}`))].slice(-4).join("\n")}` : "");
