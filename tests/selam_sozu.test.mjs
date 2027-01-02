// Selam, teşekkür, veda ve "ne durumdayız": kayıttaki gerçek durumla yanıtlanır. Yanında başka söz varsa o söz okunur.
import assert from "node:assert/strict";
import { test } from "node:test";
import { gunSorusu } from "../video/telegram/gun_sorusu.js";
import { selamsiz, selamSozu, selamYaniti } from "../video/telegram/selam_sozu.js";

test("selamın türü Mert'in yazdığı gibi okunur", () => {
  for (const [tur, sozler] of Object.entries({
    selam: ["selam", "sa kanka", "günaydın", "hayırlı sabahlar herkese", "orda mısın", "iyi akşamlar hocam"],
    hal: ["naber", "nasılsın kanka iyi misin", "nasıl gidiyo", "günaydın nasılsın"],
    tesekkur: ["teşekkürler", "eyvallah abi", "çok sağ ol", "eline sağlık", "tamam teşekkürler"],
    ovgu: ["aferin bot", "helal olsun", "süpersin"],
    veda: ["iyi geceler", "ben yatıyorum görüşürüz", "bugünlük bu kadar"],
    genel: ["ne durumdayız", "durumlar nasıl", "işler nasıl gidiyo", "selam ne durumdayız", "son durum"],
  })) for (const s of sozler) assert.equal(selamSozu(s), tur, s);
});

test("iş, soru ve hikâye cümlesi selam sanılmaz", () => {
  for (const s of ["selam veren çocuk videosu yap", "selam bakiye kaç", "günaydın gece kaç video bitti", "kanal nasıl gidiyo", "iyi geceler videosu yap", "teşekkürler ama olmadı", "son videonun durumu ne", "güzel olmamış", "allah razı olsun diyen dede", "kuyruk ne durumda"])
    assert.equal(selamSozu(s), "", s);
  assert.equal(gunSorusu("her şey yolunda mı"), "herSey"); // kendi yanıtı olan soru selama düşmez
  assert.equal(gunSorusu("günaydın gece kaç video bitti"), "adet");
});

test("yanıt selamın kendisiyle başlar, yanına yalnız kayıttaki durum yazılır", () => {
  const d = { durum: ["Şu an süren üretim yok.", "1 video onayını bekliyor."], suren: "", deneme: "Sıradaki deneme 09:00." };
  assert.deepEqual(selamYaniti("selam", "sa kanka", d), ["Aleyküm selam!", false, ...d.durum]);
  assert.equal(selamYaniti("selam", "günaydın", d)[0], "Günaydın!");
  assert.deepEqual(selamYaniti("genel", "ne durumdayız", d), d.durum);
  assert.deepEqual(selamYaniti("veda", "iyi geceler", d), ["İyi geceler!", "Sıradaki deneme 09:00."]);
  assert.deepEqual(selamYaniti("veda", "görüşürüz", { ...d, suren: '"Ada" üretiliyor, %40 bitti.' }), ["Görüşürüz!", '"Ada" üretiliyor, %40 bitti. Bitince haber veririm.']);
  assert.equal(selamYaniti("tesekkur", "sağ ol", {}).length, 1);
});

test("selamla başlayan sözün ardındaki söz ayrılır; selamın kendisi ve hikâye cümlesi bölünmez", () => {
  for (const [s, selam, kalan] of [["günaydın kanka yüklendi mi", "Günaydın!", "yüklendi mi"], ["Selam, son videoyu gizle", "Selam!", "son videoyu gizle"], ["iyi akşamlar otopilotu kapat", "İyi akşamlar!", "otopilotu kapat"], ["sa abi naber kuyrukta ne var", "Aleyküm selam!", "kuyrukta ne var"], ["teşekkürler şimdi kuyruğu boşalt", "", "şimdi kuyruğu boşalt"], ["naber bakiye kaç", "", "bakiye kaç"]])
    assert.deepEqual(selamsiz(s), [selam, kalan], s);
  for (const s of ["günaydın", "selam", "selam kanka", "günaydın nasılsın", "selam veren asker", "teşekkür eden çocuk", "as kadını elinde tutar", "merhaba diyen robot", "iyi günler dileyen adam", "kedi selam verir", "bakiye kaç", "", "yüklendi mi", "nasıl gidiyo işler"]) assert.deepEqual(selamsiz(s), ["", s], s);
});
