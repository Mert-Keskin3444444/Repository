#!/usr/bin/env bash
# Wan2.1 API uç nokta duman testi (smoke test).
# Kullanım: bash tools/test_endpoints.sh [host]
# Örnek:   bash tools/test_endpoints.sh http://localhost:7860
# Not: Pod'da çalıştırın. GPU gerektiren uçlar model yüklenene kadar 503 verebilir.

set -uo pipefail

HOST="${1:-http://localhost:7860}"
PASS=0; FAIL=0; SKIP=0

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'

pass() { echo -e "${GREEN}✓${NC} $1"; ((PASS++)) || true; }
fail() { echo -e "${RED}✗${NC} $1"; ((FAIL++)) || true; }
skip() { echo -e "${YELLOW}⚠${NC} $1"; ((SKIP++)) || true; }

http_status() {
  curl -s -o /dev/null -w "%{http_code}" --max-time 15 "$@"
}

# ------------------------------------------------------------------
# 1. Sunucunun hazır olmasını bekle
# ------------------------------------------------------------------
echo "=== Wan2.1 Duman Testi === $HOST"
echo "Sunucu bekleniyor..."
for i in $(seq 1 30); do
  code=$(http_status "$HOST/health" 2>/dev/null || echo "000")
  if [ "$code" = "200" ]; then
    echo "Sunucu hazır (${i}. denemede)"
    break
  fi
  if [ "$i" = "30" ]; then
    fail "Sunucu 30 denemede yanıt vermedi — test durduruluyor"
    exit 1
  fi
  sleep 10
done
echo ""

# ------------------------------------------------------------------
# 2. GET / — web arayüzü
# ------------------------------------------------------------------
code=$(http_status "$HOST/")
if [ "$code" = "200" ]; then
  pass "GET /  → 200 (web arayüzü)"
else
  fail "GET /  → $code (200 beklendi)"
fi

# ------------------------------------------------------------------
# 3. GET /health
# ------------------------------------------------------------------
response=$(curl -s --max-time 10 "$HOST/health")
code=$(http_status "$HOST/health")
if [ "$code" = "200" ]; then
  model=$(echo "$response" | grep -o '"model":"[^"]*"' | head -1 || true)
  pass "GET /health → 200  $model"
else
  fail "GET /health → $code"
fi

# ------------------------------------------------------------------
# 4. POST /generate (small, 1 clip, 1 step)
# ------------------------------------------------------------------
code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 300 \
  -X POST "$HOST/generate" \
  -H "Content-Type: application/json" \
  -d '{"prompt":"a cat walking","resolution":"small","duration":0,"steps":1,"enhance":false,"seed":1}')
case "$code" in
  200) pass "POST /generate → 200 (video üretildi)" ;;
  503) skip "POST /generate → 503 (model hazır değil / kuyruk dolu — normal)" ;;
  422) fail "POST /generate → 422 (schema değişmi?)" ;;
    *) fail "POST /generate → $code" ;;
esac

# ------------------------------------------------------------------
# 5. POST /shorts
# ------------------------------------------------------------------
code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 300 \
  -X POST "$HOST/shorts" \
  -H "Content-Type: application/json" \
  -d '{"prompt":"vertical waterfall","duration":5,"seed":1}')
case "$code" in
  200) pass "POST /shorts → 200" ;;
  503) skip "POST /shorts → 503 (model hazır değil — normal)" ;;
  422) fail "POST /shorts → 422 (schema hatası)" ;;
    *) fail "POST /shorts → $code" ;;
esac

# ------------------------------------------------------------------
# 6. POST /upscale — küçük test videosu
# ------------------------------------------------------------------
if command -v ffmpeg &>/dev/null; then
  TMPVID=$(mktemp /tmp/smoke_XXXXXX.mp4)
  ffmpeg -y -f lavfi -i color=c=blue:size=64x64:rate=16 -t 1 \
    -c:v libx264 -pix_fmt yuv420p "$TMPVID" 2>/dev/null
  code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 120 \
    -X POST "$HOST/upscale" \
    -F "video=@${TMPVID};type=video/mp4")
  rm -f "$TMPVID"
  case "$code" in
    200) pass "POST /upscale → 200" ;;
    503) skip "POST /upscale → 503 (upscaler hazır değil — normal)" ;;
    422) fail "POST /upscale → 422 (schema hatası)" ;;
      *) fail "POST /upscale → $code" ;;
  esac
else
  skip "POST /upscale → atlandı (ffmpeg yok)"
fi

# ------------------------------------------------------------------
# 7. POST /tts
# ------------------------------------------------------------------
code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 60 \
  -X POST "$HOST/tts" \
  -H "Content-Type: application/json" \
  -d '{"text":"merhaba","lang":"tr"}')
case "$code" in
  200) pass "POST /tts → 200 (ses üretildi)" ;;
  500|503) skip "POST /tts → $code (Chatterbox kurulu değil — normal)" ;;
  422) fail "POST /tts → 422 (schema hatası)" ;;
    *) fail "POST /tts → $code" ;;
esac

# ------------------------------------------------------------------
# 8. POST /lipsync — eksik dosya ile 422 beklenir (schema doğrulaması)
# ------------------------------------------------------------------
code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 15 \
  -X POST "$HOST/lipsync")
if [ "$code" = "422" ]; then
  pass "POST /lipsync (eksik dosya) → 422 (schema doğrulaması çalışıyor)"
else
  fail "POST /lipsync (eksik dosya) → $code (422 beklendi)"
fi

# ------------------------------------------------------------------
# 9. GET /estimate
# ------------------------------------------------------------------
code=$(http_status "$HOST/estimate?duration=5&resolution=small")
if [ "$code" = "200" ]; then
  pass "GET /estimate → 200"
else
  fail "GET /estimate → $code"
fi

# ------------------------------------------------------------------
# Özet
# ------------------------------------------------------------------
echo ""
echo "=== Sonuç ==="
echo -e "  ${GREEN}Geçti${NC}: $PASS"
echo -e "  ${RED}Kaldı${NC}: $FAIL"
echo -e "  ${YELLOW}Atlandı${NC}: $SKIP"
echo ""

[ "$FAIL" -gt 0 ] && exit 1 || exit 0
