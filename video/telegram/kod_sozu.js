/**
 * Yabancı kod soruları: "git de son commiti nasıl geri alırım", "pythonda sayı nasıl yuvarlanır", yapıştırılan kod. Sohbet yönergesi ve araçlar bu soruda
 * yalnız yer kaplar; küçük model "git reset --hard" gibi silen komutu uyarmadan yazıyordu. Soru kendi kısa yönergesiyle sorulur, kaybettiren komutu kod arar.
 * Botun kendi kodu, podu ve videosu buraya girmez: onlar iş ya da hata kaydıdır.
 */
const H = "[a-zA-ZÀ-ɏ]", soz = (x) => new RegExp(`(?<!${H})(?:${x})(?!${H})`, "u"), kucuk = (x) => String(x).toLocaleLowerCase("tr");
const EK = "(?:['’]?(?:[dt][ae]n?|y?l[ae]|n?[ıiuü]n|y?[ıiuüae]|s[ıi]))?";
const DIL = soz(`(?:html|css|javascript|typescript|js|python|sql|regex|json|bash|powershell|c\\+\\+|c#|java|php|excel)${EK}|excel form[uü]l${H}*`);
const ARAC = soz(`git(?:hub)?${EK}(?: [ae])? .*(?:dosya|proje|klas[oö]r|commit|push|pull|merge|branch|clone|stash|rebase|checkout|repo|dal)${H}*|commit${H}*|docker${H}*|npm|pip install|node ?js${EK}|react${EK}|linux${EK}|vs ?code${EK}|terminal(?:den|de|e)(?= .*(?:dosya|klas[oö]r|komut|sil|kur))|(?:dosya|klas[oö]r|komut)${H}* .*terminal(?:den|de|e)`);
const SORU = soz("[oö]rne[kğg]i?|nas[ıi]l|ne i[sş]e|nedir|ne demek|[oö][gğ]ret(?:sene|ir misin)?|neden|niye|fark[ıi](?: ne)?|ne yapay[ıi]m|ne yapmal[ıi]y[ıi]m|hata|[cç]al[ıi][sş]m[ıi]yo(?:r)?|(?:tek|k[ıi]sa)?komut[ıiu]?(?: ne)?"), YAZ = soz("yaz(?:sana|ar m[ıi]s[ıi]n|abil[ıi]r m[ıi]s[ıi]n|[ıi]ver)?");
const ISTE = soz("kod(?:u|unu|lar[ıi])?\\s+(?:yaz(?:sana|ar m[ıi]s[ıi]n|abil[ıi]r m[ıi]s[ıi]n|[ıi]ver)?|ver(?:sene|ir misin)?|at(?:sana|ar m[ıi]s[ıi]n)?|haz[ıi]rla(?:sana|r m[ıi]s[ıi]n)?)|kod\\s+[oö]rne[gğ]i|(?:script|program|fonksiyon|betik)\\s+yaz(?:sana|ar m[ıi]s[ıi]n)?|sayfa\\s+(?:kodu\\s+)?yaz(?:sana)?|(?:bu|[sş]u) kod(?:u|lar[ıi]?)? .*(?:ne yap[ıi]?yo?r?|ne i[sş]e|nas[ıi]l [cç]al[ıi][sş][ıi]yo?r?|do[gğ]ru mu|nerede hata|neresi yanl[ıi][sş]|d[uü]zelt(?:sene)?|a[cç][ıi]kla(?:sana)?|k[ıi]salt(?:sana)?)|(?:bu|[sş]u) kod(?:u|da|daki|larda)? .*(?:hata(?:l[ıi]|s[ıi])?|yanl[ıi][sş]l?[ıi]?k?|eksik|sorun)(?: var| ne| nerede)? ?(?:m[ıi])?");
// "Şu hatayı çözsene TypeError ..." yabancı bir kodun hatasıdır; video kusuru kaydı açılıyordu.
const HATA = /(?:type|reference|syntax|name|key|value|[iı]ndex|[iı]mport|attribute|modulenotfound|range|runt[iı]me)\s?error|traceback|cannot read propert|(?<![a-zA-ZÀ-ɏ])(?:null\s?pointer|npm err|unexpected token|segmentation fault|merge conflict)|[iı]s not (?:defined|a function)/u;
// Aynı yazı botun kendi ekranında, podda ya da üretimde çıktıysa bizim hatamızdır, kaydı açılır.
const BIZDE = /ekran|(?<![a-zA-ZÀ-ɏ])(?:bot|pod|vds|runpod|video|[uü]retim|kuyruk|d[uü][gğ]me|sahne|altyaz|telegram|anahtar|token|key(?![a-zA-ZÀ-ɏ]))|❌|⚠|\[otonom|daemon/u;
const BOTUN = soz(`senin|kendi|kendin${H}*|botun|koduna|kodundaki|kodunda`);
// Python yılanı, "kod adı kartal", "kod yazan çocuk": sahne sözleridir.
const SAHNE = /(?<![a-zA-ZÀ-ɏ])y[ıi]lan|kod ad[ıi]|(?:giri[sş]|do[gğ]rulama|onay|davet|indirim|sms) kod|(?:video|sahne)(?:su|si)?\s+(?:yap|[cç]ek|[uü]ret)/u;
// Tek satırda sorulan kod: "bu kodda hata var mı print(a"
const YAPISIK = soz("(?:bu|[sş]u) kod(?:u|da|daki|lar[ıi]?|un)? .*(?:hata(?:l[ıi]|s[ıi])?|yanl[ıi][sş]l?[ıi]?k?|eksik|sorun|[cç]al[ıi][sş]m[ıi]yo?r?)");
const SATIR = /[{};]\s*$|^\s*(?:def|import|from|const|let|var|function|for|while|if|elif|class|print|return|SELECT|INSERT|UPDATE|#include|public|<\/?[a-z][\w-]*[ >])|^\s*[\w.]+\s*\(.*\)\s*$|^\s*[\w.[\]]+\s*=\s*\S/;

/** "hata": hata yazısı; "kod": kod isteği ya da sorusu; "yapistirma": kod satırları. Hiçbiri değilse "". */
export function kodTuru(metin) {
  const ham = String(metin), satir = ham.split("\n").filter((s) => s.trim()), x = kucuk(ham).replace(/\s+/g, " ").trim();
  if (satir.length > 2 && satir.filter((s) => SATIR.test(s)).length >= Math.max(2, satir.length / 2) && !BIZDE.test(kucuk(satir[0]))) return "yapistirma";
  if (x.split(" ").length > 45 || BOTUN.test(x) || SAHNE.test(x)) return "";
  if (HATA.test(x)) return !BIZDE.test(x) && /[cç][oö]z|d[uü]zelt|neden|niye|nedir|ne demek|nas[ıi]l|hata|al[ıi]yo|veriyo|yard[ıi]m|[cç][ıi]kt[ıi]/u.test(x) ? "hata" : "";
  if (YAPISIK.test(x) && /[(){};=<>"'`]/.test(ham)) return "yapistirma";
  return ISTE.test(x) || (DIL.test(x) && (SORU.test(x) || YAZ.test(x))) || (ARAC.test(x) && SORU.test(x) && !BIZDE.test(x)) ? "kod" : "";
}
/** Az önceki yanıt koddu, bu söz onun devamı mı? "çalışmadı", "tersten sıralasın", "açıkla". */
const DEVAM = soz(`olmad[ıi]|[cç]al[ıi][sş]m(?:ad[ıi]|[ıi]yo?r?)|hata (?:verdi|veriyo?r?|ald[ıi]m)|k[ıi]salt(?:sana)?|a[cç][ıi]kla(?:sana)?|tersten|b[uü]y[uü]kten|k[uü][cç][uü]kten|tarihe g[oö]re|kod(?:u|a|da|un)?|sat[ıi]r${H}*|fonksiyon${H}*|dosya${H}*|klas[oö]r${H}*|komut${H}*|terminal${H}*|windows${H}*|mac(?:te|ta)?|program${H}*|s[uü]tun${H}*|h[uü]cre${H}*|commit${H}*|nas[ıi]l [cç]al[ıi][sş]t[ıi]r[ıi](?:r[ıi]m|cam|ca[gğ][ıi]m)|nereye yap[ıi][sş]t[ıi]r${H}*`);
export const kodDevami = (metin, onceki) => /^[ \t]*```/m.test(String(onceki || "")) && String(metin).split(/\s+/).length <= 25 && DEVAM.test(kucuk(metin)) && !BIZDE.test(kucuk(metin)) && !BOTUN.test(kucuk(metin));

const TUR = {
  hata: "Yapıştırdığı bir hata yazısı. Hatanın ne demek olduğunu ve en olası nedenini en çok iki cümleyle söyle, düzelten kısa kodu yaz, son cümlede hatayı veren satırı göndermesini iste.",
  kod: "Kod ya da komut istiyor. Ne yaptığını bir cümleyle söyle, sonra tam çalışan en kısa kodu yaz, son cümlede nasıl çalıştırılacağını söyle.",
  yapistirma: "Kod yapıştırdı. Ne istediğini yazmadıysa kodun ne yaptığını iki cümleyle anlat; hata varsa hangi satırda olduğunu ve düzeltilmiş hâlini yaz.",
};
// "Excelde iki sütunu nasıl birleştiririm" sorusuna 22 satırlık PowerShell yazıyordu: istenen bir formüldür.
const EXCEL = soz(`excel${H}*`), EXCEL_KODU = soz("makro|vba|python(?:da|la)?|powershell|script|kod(?:u|la)?");
const EXCEL_YOLU = `
- Excel sorusu: önce hücreye yazılacak tek formülü ver, hangi hücreye yazılacağını ve aşağı nasıl çekileceğini söyle. Makro, PowerShell ya da Python yazma.
- Excel Türkçedir: işlev adları Türkçe, ayıraç noktalı virgüldür. TOPLA=SUM, EĞER=IF, DÜŞEYARA=VLOOKUP, EĞERSAY=COUNTIF, ETOPLA=SUMIF, ORTALAMA=AVERAGE, EĞERHATA=IFERROR, SOLDAN=LEFT, SAĞDAN=RIGHT, UZUNLUK=LEN, KIRP=TRIM, BUGÜN=TODAY. Yazıları birleştirmek için =A2&" "&B2.`;
/** Modele giden konuşma: araçsız ve DURUM'suz. */
export const kodIstek = (metin, tur, gecmis = []) => [
  { role: "system", content: `Usta bir yazılımcısın, yazılım bilmeyen birine yardım ediyorsun. Türkçe, sade ve kısa yaz, "sen" diye konuş; selam, övgü ve "başka sorun var mı" yazma.
- Kodu ve komutu \`\`\` satırları arasına koy, en çok 40 satır. Açıklama kodun dışında, en çok dört cümle olsun.
- Yazmadan önce kodu aklından örnek bir girdiyle çalıştır: boş girdi, eksik dosya ve Türkçe harf bozmasın.
- Aynı işi yapan kayıpsız yol varsa önce onu yaz. Dosya, kayıt ya da değişiklik silen komutu ancak gerekiyorsa, neyi sildiğini söyleyerek yaz.
- Bilmediğin işlevi, seçeneği ya da paketi uydurma; emin değilsen söyle. Bilgisayarı Windows say, komut başka sistemde değişiyorsa onu da yaz.${EXCEL.test(kucuk(metin)) && !EXCEL_KODU.test(kucuk(metin)) ? EXCEL_YOLU : ""}` },
  ...gecmis.slice(-2).map((m) => ({ role: m.role === "user" ? "user" : "assistant", content: String(m.parts?.[0]?.text || "").slice(0, 2500) })),
  { role: "user", content: `${String(metin).slice(0, 5000)}\n\n(${TUR[tur] || "Az önceki kodla ilgili. İstediği değişikliği yapıp kodun tamamını yeniden yaz; yalnız soruyorsa kısaca yanıtla."})` },
];

// Geri alınamayan komutlar: [desen, ne kaybolur, kayıpsız yol]. Model yazmayı unutsa da uyarı yanıtın sonuna eklenir.
const SILEN = [
  [/git\s+reset\s+--hard/i, "kaydetmediğin değişiklikleri de siler", "Yalnız son commit'i geri alıp dosyaları korumak için: git reset --soft HEAD~1"],
  [/git\s+push\s+(?:\S+\s+)*(?:--force(?!-with-lease)|-f)(?!\S)/i, "uzaktaki commit'leri ezer", "Başkasının işini ezmemek için: git push --force-with-lease"],
  [/git\s+clean\s+-\w*f/i, "git'e eklenmemiş dosyaları siler", "Önce neyin silineceğini gör: git clean -n"],
  [/git\s+branch\s+-D/, "birleşmemiş commit'leri olan dalı da siler", "Birleşmemişse durması için: git branch -d"],
  [/(?<![\w-])rm\s+-\w*[rf]|Remove-Item\b.*-(?:Recurse|Force)|(?<![\w-])(?:del|rd|rmdir)\s+(?:.*\s)?\/[sq]|shutil\.rmtree|os\.(?:remove|unlink)\(/i, "dosyaları çöp kutusuna atmadan, kalıcı siler", "Önce klasörün bir kopyasını al ve yolu iki kez kontrol et"],
  [/\b(?:drop\s+(?:table|database)|truncate\s+table)\b/i, "tabloyu içindeki kayıtlarla siler", "Önce yedek al"],
  [/\bdelete\s+from\s+[\w.`"[\]]+\s*(?:;|$)/im, "tablodaki bütün kayıtları siler", "Yalnız bir kısmını silmek için WHERE ekle, önce aynı koşulla SELECT çalıştır"],
  [/\bformat\s+[a-z]:|\bmkfs|\bdd\s+if=/i, "diskteki her şeyi siler", "Disk harfini iki kez kontrol et"],
  [/docker\s+(?:system|volume)\s+prune/i, "kullanılmayan kayıtları ve imajları siler", "Önce ne olduğunu gör: docker system df"],
];
/** Kodun dışındaki yıldız, başlık ve ters tırnak işaretleri Telegram'da olduğu gibi görünür, silinir; kodun içine dokunulmaz. */
export const kodYazisi = (cevap) => String(cevap || "").trim().split(/^([ \t]*```[^\n]*$)/m).reduce((x, p) => (/^[ \t]*```/.test(p) ? { yazi: x.yazi + p, kod: !x.kod } : { ...x, yazi: x.yazi + (x.kod ? p : p.replace(/\*\*|__(?=\S)|(?<=\S)__|^#+ /gm, "").replace(/`([^`\n]+)`/g, "$1")) }), { yazi: "", kod: false }).yazi;
/** Yanıttaki kodda kaybettiren komut varsa sonuna uyarı ekler; yanıt zaten uyarıyorsa dokunmaz. */
export function tehlikeliyiSoyle(cevap) {
  const parca = String(cevap).split(/^[ \t]*```.*$/m), disi = kucuk(parca.filter((_, i) => i % 2 === 0).join(" ")), uyardi = /kal[ıi]c[ıi]|geri al[ıi]namaz|geri getir[a-zA-ZÀ-ɏ]*mez|kaybolur|kaybedersin|yedek al|dikkat/u.test(disi);
  const bulunan = uyardi ? [] : SILEN.filter(([r]) => r.test(cevap)).slice(0, 2);
  return bulunan.length ? `${String(cevap).trim()}\n\n${bulunan.map(([, ne, yol]) => `⚠️ Dikkat: bu komut ${ne}. ${yol}.`).join("\n")}` : String(cevap).trim();
}
