// "cocuk ucurtma ucuruyo" yazılsa da konu tanınır. Harf tamamlanır, sözcük değişmez.
import assert from "node:assert/strict";
import { test } from "node:test";
import { duzgunYaz, konusmaDili } from "../video/telegram/yazim.js";
import { yontemBilgisi } from "../video/telegram/yontem.js";
import { ozgunAd } from "../video/telegram/taninan.js";

test("Türkçe harfsiz yazılan konu harfleriyle yazılır ve tanınır", () => {
  for (const [yazilan, dogrusu] of [
    ["cocuk ucurtma ucuruyo", "çocuk uçurtma uçuruyor"], ["yasli adam karda kaybolan kopegini ariyor", "yaşlı adam karda kaybolan köpeğini arıyor"], ["sihirbaz sapkadan tavsan cikariyor", "sihirbaz şapkadan tavşan çıkarıyor"], ["Istanbulda kar yagiyor", "İstanbulda kar yağıyor"],
    ["padisah kilik degistirip carsiya iniyor", "padişah kılık değiştirip çarşıya iniyor"], ["annesi hasta olan kiz ilac ariyor", "annesi hasta olan kız ilaç arıyor"], ["ataturk samsuna cikiyor", "atatürk samsuna çıkıyor"], ["araba yarisi", "araba yarışı"], ["kurbaga prens oluyor", "kurbağa prens oluyor"], ["adam karisina surpriz yapiyor", "adam karısına sürpriz yapıyor"],
  ]) assert.equal(duzgunYaz(yazilan), dogrusu);
  assert.match(yontemBilgisi(duzgunYaz("cocuk ucurtma ucuruyo")), /baklava/);
  assert.equal(ozgunAd(duzgunYaz("orumcek adam kuleye tirmaniyor")), "Maskeli tırmanıcı kahraman kuleye tırmanıyor");
});

test("düzgün yazılmış ve yabancı dildeki konu olduğu gibi kalır", () => {
  for (const x of ["kedi bal yiyor", "radyo dinleyen dede", "robot", "The robot walks in the city", "A cat and a dog", "Köpeğin adı Karabas", "", "Mehmet Amca balina izliyor", "deneme 123"]) assert.equal(duzgunYaz(x), x, x);
  assert.equal(duzgunYaz(undefined), undefined);
  assert.equal(duzgunYaz(null), null);
});

test("konuşma dili yazı diline döner; radyo, stüdyo, Tokyo bozulmaz", () => {
  for (const [a, b] of [["bi adam yolda para buluyo", "bir adam yolda para buluyor"], ["Çocuklar kaçıyolar", "Çocuklar kaçıyorlar"], ["Kedi hiç bişey yemiyo", "Kedi hiç bir şey yemiyor"], ["Tokyo'da radyo stüdyosu", "Tokyo'da radyo stüdyosu"], ["Bi'şey yok", "Bi'şey yok"]]) assert.equal(konusmaDili(a), b);
});
