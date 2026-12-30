// Yapay zekânın yazdığı kod yalnız bu kafeste çalışır: yetkisiz ayrı kullanıcı, kendi süreç listesi, internet yok, ortamda anahtar yok.
// Ayrı ortam vermek tek başına yetmez: aynı kullanıcı, onarıcının ortamını /proc altından okuyabilirdi.
import { spawn } from "node:child_process";
import { dirname } from "node:path";

const YEREL_AG = 'import fcntl,socket,struct; fcntl.ioctl(socket.socket(), 0x8914, struct.pack("16sh", b"lo", 0x49))'; // yalnız 127.0.0.1
const ICERI = `[ "$1" = yerel ] && { python3 -c '${YEREL_AG}' || exit 99; }; sn=$2; shift 2; exec timeout -s KILL "$sn" setpriv --reuid=65534 --regid=65534 --clear-groups --no-new-privs env -i "$@"`;
const ORTAM = [`PATH=${dirname(process.execPath)}:/usr/local/bin:/usr/bin:/bin`, "HOME=/tmp", "TZ=UTC"];
const KOMUT = [...(process.getuid?.() === 0 ? [] : ["sudo", "-n"]), "unshare", "--net", "--pid", "--fork", "--mount-proc", "sh", "-c", ICERI, "kafes"];

function ac(arglar, { cwd, giris = "", saniye, yerelAg }) {
  return new Promise((bitti) => {
    const s = spawn(KOMUT[0], [...KOMUT.slice(1), yerelAg ? "yerel" : "yok", String(saniye), ...ORTAM, ...arglar], { cwd, env: { PATH: process.env.PATH } });
    let cikti = "", hata = "";
    s.stdout.setEncoding("utf8").on("data", (d) => void (cikti += d));
    s.stderr.setEncoding("utf8").on("data", (d) => void (hata = (hata + d).slice(-20000)));
    s.stdin.on("error", () => {}).end(giris);
    s.on("error", (h) => bitti({ kod: 99, cikti, hata: String(h.message) }));
    s.on("close", (kod) => bitti({ kod, cikti, hata }));
  });
}

let hazir;
/** node'u kafeste çalıştırır. Dönen: { kod, sureDoldu, cikti, hata }. Kafes kurulamıyorsa kod hiç çalıştırılmaz. */
export async function kafeste(arglar, secenek) {
  if (/(?:^|\/)(?!onarici)[^/]*\.test\.mjs$/.test(process.argv[1] || "")) throw new Error("Kafes açan denemenin adı onarici ile başlar: bot kendi test turunu kafeste koşar, orada ikinci kafes açılmaz.");
  hazir ||= ac(["true"], { cwd: "/", saniye: 20, yerelAg: true });
  const h = await hazir;
  if (h.kod !== 0) throw new Error(`Deneme kafesi kurulamadı: ${h.hata.trim().slice(-200) || h.kod}`);
  const s = await ac([process.execPath, ...arglar], secenek);
  return { ...s, sureDoldu: s.kod === 137 || s.kod === 124 };
}
