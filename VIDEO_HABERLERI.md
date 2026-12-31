# Video haberleri

Bot bir videoyu bitirdiği ya da bitiremediği anda bu PR'ın altına tek satır yazılır. PR'ı izleyen ekip aynı dakikada haber alır ve videoyu
incelemeye başlar.

- Birleştirilmez, kapatılmaz: açık durması yeter.
- Satırda yalnız işin sonucu ve süresi yazar; konu, başlık ve bağlantı yazılmaz.
- Haberi bot gönderir (`video/telegram/haber.js`), buraya `.github/workflows/video_haberi.yml` yazar. Ekip çalışmasa da botun işi etkilenmez.
