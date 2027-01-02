// "git de son commiti nasıl geri alırım", yapıştırılan kod, "çalışmadı": kod sorusu kendi yoluyla yanıtlanır, kaybettiren komut uyarısız gitmez.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { kodDevami, kodTuru, kodYazisi, tehlikeliyiSoyle, kodIstek } from "../video/telegram/kod_sozu.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const KOD = "def topla(a, b):\n    return a + b\nprint(topla(2, 3))";

test("kod sorusu tanınır; botun kendi hatası, giriş kodu ve sahne sözü kod sorusu değildir", () => {
  for (const soz of ["git de son commiti nasıl geri alırım", "bana bi python kodu yaz klasördeki mp4 leri isme göre sıralasın", "klasördeki dosyaları nasıl silerim terminalden", "git pull yapınca conflict çıktı ne yapayım", "excelde iki sütunu nasıl birleştiririm", "javascriptte diziyi nasıl ters çeviririm", "pythonda virgüllü sayı nasıl yuvarlanır", "docker container nasıl durdurulur", "npm install hata veriyo", "bu kod ne yapıyo: for i in range(3): print(i)", "github a nasıl dosya atarım", "bu koddaki hata ne", "python ile video nasıl kesilir", "kod yazsana bana hesap makinesi"]) assert.equal(kodTuru(soz), "kod", soz);
  for (const soz of ["şu hatayı çözsene TypeError cannot read properties of undefined reading map", "IndexError list index out of range niye çıkıyo"]) assert.equal(kodTuru(soz), "hata", soz);
  for (const soz of [KOD, `şunu düzelt\n${KOD}`, 'bu kodda hata var mı print("a"']) assert.equal(kodTuru(soz), "yapistirma", soz);
  for (const soz of ["bot kodunu düzelt", "bu kodla indirim yap", "github a video yükle", "bilgisayarcı çocuk kod yazar robot uyanır", "kod yazan çocuk uyuyakalır", "python yılanı nasıl avlanır", "başlığa kod adı kartal yaz", "kendi koduna yeni düğme ekle", "senin kodunda TypeError var düzelt", "bot TypeError hatası veriyo", "üretim KeyError ile durdu niye", "java adasında geçen video yap", "havaalanı terminalinde kaybolan valiz", "groq key nasıl alınır", "github token nasıl yenilenir", "bana giriş kodu ver", "docker podda nasıl çalışıyo", "1. sahne: kız koşar\n2. sahne: adam durur\n3. sahne: köpek gelir"]) assert.equal(kodTuru(soz), "", soz);
  const kodlu = "Sıralar.\n```py\nx.sort()\n```";
  for (const soz of ["çalışmadı", "tersten sıralasın", "bunu nasıl çalıştırıcam", "açıklasana", "dosyalarım silinmesin ama"]) assert.ok(kodDevami(soz, kodlu), soz);
  for (const soz of ["son videoyu sil", "videoda kod yazan çocuk olsun", "teşekkürler", "bakiyem ne kadar", "kuyrukta ne var"]) assert.ok(!kodDevami(soz, kodlu), soz);
  assert.ok(!kodDevami("çalışmadı", "Video kuyruğa eklendi."));
});

test("geri alınamayan komutun sonuna neyi sildiği ve kayıpsız yolu yazılır; zaten uyaran yanıta dokunulmaz", () => {
  for (const [kod, uyari] of [["git reset --hard HEAD~1", /--soft HEAD~1/], ["git push origin main --force", /--force-with-lease/], ["git clean -fd", /git clean -n/], ["rm -rf eski", /kalıcı siler/], ["Remove-Item .\\eski -Recurse", /kalıcı siler/], ["del /s *.tmp", /kalıcı siler/], ["DROP TABLE kisiler;", /yedek al/], ["DELETE FROM kisiler;", /WHERE/]]) assert.match(tehlikeliyiSoyle(`Şunu çalıştır:\n\`\`\`\n${kod}\n\`\`\``), uyari, kod);
  for (const kod of ["git reset --soft HEAD~1", "git push --force-with-lease", "git clean -n", "DELETE FROM kisiler WHERE id = 3;", "mp4.sort()", "git revert HEAD"]) assert.doesNotMatch(tehlikeliyiSoyle(`Olur:\n\`\`\`\n${kod}\n\`\`\``), /⚠️/, kod);
  assert.equal(kodYazisi("## Adımlar\n1. **Terminali** aç, `cd x` yaz.\n```py\n# başlık\na = b**c  # `x`\n__init__()\n```\n**Bitti**"), "Adımlar\n1. Terminali aç, cd x yaz.\n```py\n# başlık\na = b**c  # `x`\n__init__()\n```\nBitti");
  const uyaran = "Bu komut değişikliklerini kalıcı siler.\n```\ngit reset --hard\n```";
  assert.equal(tehlikeliyiSoyle(uyaran), uyaran);
});

test("Excel sorusunda formül istenir, makro istenmişse istenmez", () => {
  const yonerge = (soz) => kodIstek(soz, kodTuru(soz))[0].content;
  for (const soz of ["excelde iki sütunu nasıl birleştiririm", "excel formülü yaz toplasın"]) assert.match(yonerge(soz), /tek formülü ver/, soz);
  for (const soz of ["excel için makro kodu yaz", "pythonla excel nasıl okunur", "pythonda sayı nasıl yuvarlanır"]) assert.doesNotMatch(yonerge(soz), /formülü ver/, soz);
});

test("kod sorusu araçsız ve kısa yönergeyle sorulur; devamında önceki kod modele gider, video işi açılmaz", async () => {
  const store = new Map(), tg = [], ai = [], yanitlar = ["Son commit'i geri alır.\n```bash\ngit reset --hard HEAD~1\n```\nProje klasöründe çalıştır.", "Dosyaları korur.\n```bash\ngit reset --soft HEAD~1\n```"];
  const env = { TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", GROQ_API_KEY: "G", CHAT_MEMORY: {
    get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
    put: async (k, v) => void store.set(k, String(v)), delete: async (k) => void store.delete(k) } };
  globalThis.fetch = async (url, init = {}) => {
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null;
    if (String(url).includes("api.telegram.org")) return tg.push(govde), Response.json({ ok: true, result: { message_id: 900 } });
    if (!String(url).includes("groq.com")) return Response.json({});
    ai.push(govde);
    return Response.json({ choices: [{ message: { content: yanitlar.shift() } }] });
  };
  const yaz = async (text) => {
    let p;
    tg.length = 0;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") }, body: JSON.stringify({ message: { text, from: { id: 42 }, chat: { id: 42 } } }) }), env, { waitUntil: (x) => (p = x) });
    await p;
    return tg.filter((m) => m?.text).map((m) => m.text).join("\n");
  };
  const ilk = await yaz("git de son commiti nasıl geri alırım");
  assert.match(ilk, /git reset --hard HEAD~1[^]*⚠️ Dikkat: bu komut kaydetmediğin değişiklikleri de siler[^]*--soft/);
  assert.equal(ai[0].tools, undefined);
  assert.ok(ai[0].messages.length === 2 && JSON.stringify(ai[0].messages).length < 2600, String(JSON.stringify(ai[0].messages).length));
  assert.match(await yaz("dosyalarım silinmeden olmadı mı bu kod"), /--soft/);
  assert.ok(JSON.stringify(ai[1].messages).includes("git reset --hard HEAD~1") && ai.length === 2);
});
