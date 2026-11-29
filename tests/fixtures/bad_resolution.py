# KASITLI BOZUK — test_rules.py::test_resolution_divisible_by_16 tarafından yakalanir
# 541 % 16 = 5  → Wan2.1 bu boyutla tensor hatası verir
width, height = 541, 960   # 541/16 = 33.8125 → hata
# Duzeltme: 544x960 (544/16=34, 960/16=60)
