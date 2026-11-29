#!/usr/bin/env bash
# KASITLI BOZUK — test_rules.py::test_no_temp_branch_in_startup tarafından yakalanir
# Hata: gecici (oturum bazli) dal adi prod koduna girmiş
BRANCH="claude/my-temp-session"
BASE="https://raw.githubusercontent.com/owner/repo/${BRANCH}/video/runpod"
curl -fsSL "${BASE}/server.py" -o /root/server.py
# Duzeltme: BRANCH="main" kullanilmali
