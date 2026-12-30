// Botun kendine yazdığı özellikler bu testlerde yoktur: her akşam 20.00'de yazan bir özellik, "zamanlayıcı şu mesajı atar" diyen testi bozmasın.
// Bozarsa hem o özellik hiç eklenemez hem de eklendiyse sonraki yayın durur. Botu yükleyen satırdan önce içe alınır.
import { OZELLIKLER } from "../video/telegram/ozellik_liste.js";

for (const ad of Object.keys(OZELLIKLER)) delete OZELLIKLER[ad];
