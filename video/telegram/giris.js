/**
 * Yayınlanan giriş dosyası: botun kendisi ve yanında yalnız dış nöbetçinin (video/nobetci) çağırabildiği DisNobet. DisNobet'in internetten
 * adresi yoktur, ona ancak aynı Cloudflare hesabında servis bağlantısı tanımlayan worker ulaşır. "cloudflare:workers" yalnız Cloudflare'de
 * açıldığı için ayrı dosyadadır: testler botu cloudflare_worker.js'ten açar.
 */
import { WorkerEntrypoint } from "cloudflare:workers";
import bot from "./cloudflare_worker.js";
import { disNobetKimligi } from "./nobetci.js";

export { OrtakDeger, SenaryoYazari } from "./cloudflare_worker.js";
export default bot;

export class DisNobet extends WorkerEntrypoint {
  /** Nöbetçinin bot ayakta değilken Mert'e yazması ve onarıcıyı çağırması için gerekenler. */
  kimlik() {
    return disNobetKimligi(this.env);
  }

  /** Zamanlayıcı durmuşsa turu nöbetçi yaptırır: boşta kalan podu kapatmak ona bağlı. */
  async tur() {
    await bot.scheduled({}, this.env, this.ctx);
  }
}
