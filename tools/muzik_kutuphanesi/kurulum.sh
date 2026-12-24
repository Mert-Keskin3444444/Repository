#!/usr/bin/env bash
# Fon müziği kütüphanesini (CC0, insan onaylı id listesi) kalıcı volume'e kurar.
# İdempotent + DEVAM EDEBİLİR: yalnız tam tur bittiğinde yazılan .kurulum_tamam işareti varsa atlar. Pod arada
# kapanırsa (yarım indirme) işaret yoktur; sonraki açılış kaldığı yerden sürer (topla.py katalogdaki id'leri
# yeniden indirmez). MERT_MUZIK_ZORLA=1: işarete bakmadan yeniden dener.
# Kullanım: bash tools/muzik_kutuphanesi/kurulum.sh [python]   (sunucu_baslat.sh arka planda çağırır)
set -u
AYRI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${1:-python3}"
DIZIN="${MERT_MUZIK_DIZIN:-/workspace/muzik}"
if [ -f "$DIZIN/.kurulum_tamam" ] && [ -s "$DIZIN/katalog.json" ] && [ "${MERT_MUZIK_ZORLA:-0}" != "1" ]; then
    echo "[muzik] kütüphane hazır: $DIZIN ($(grep -c '"id"' "$DIZIN/katalog.json") klip)"
    exit 0
fi
mkdir -p "$DIZIN"
HATA=0
# İki kaynak SIRAYLA (ikisi de aynı katalog.json'u yazar; paralel koşu kayıt kaybettirir).
for K in opengameart archive; do
    echo "[muzik] $K kaynağından onaylı parçalar iniyor..."
    "$PY" -u "$AYRI/topla.py" --cikti "$DIZIN" --kaynak "$K" --hedef 12 --onay "$AYRI/onayli_idler.json" \
        || { HATA=1; echo "[muzik] UYARI: $K indirmesi yarım kaldı, sonraki açılışta sürecek" >&2; }
done
if [ "$HATA" = 1 ] && [ -s "$DIZIN/katalog.json" ]; then
    exit 1      # işaret yazılmaz: yazılsaydı eksik kütüphane bir daha tamamlanmazdı
elif [ -s "$DIZIN/katalog.json" ]; then
    date -u +%FT%TZ > "$DIZIN/.kurulum_tamam"
    echo "[muzik] tamam: $(grep -c '"id"' "$DIZIN/katalog.json") klip"
else
    echo "[muzik] UYARI: kütüphane kurulamadı; fon müziği istekleri MUZ_KATALOG_YOK uyarısı verecek" >&2
    exit 1
fi
