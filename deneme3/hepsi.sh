#!/bin/bash
# Podda sırayla: bash hepsi.sh <betik klasörü> <depo>. Bir adım düşse de sonraki koşar. Günlük: $C/*.log, biten: $C/BITTI
B=$1; R=$2; C=/workspace/deney/deneme3; mkdir -p $C; export HF_HOME=/workspace/hf HF_HUB_OFFLINE=1 KANDINSKY_HOME=/workspace/hf/kandinsky PYTHONUNBUFFERED=1
K=/workspace/apps/kandinsky-6/.venv/bin/python; V=/workspace/envs/video/bin/python; cp $B/* $C/ 2>/dev/null
adim() { ad=$1; shift; date -u "+$ad basladi %T" >> $C/sira.log; "$@" > $C/$ad.log 2>&1; echo "$ad bitti rc=$? $(date -u +%T)" >> $C/sira.log; }
cd $R; HF_HUB_OFFLINE=0 adim uctan_uca $V $B/uctan_uca.py $R/video $B/yatay_pixar_is.json $C/yatay 1080p60
cd /workspace/apps/kandinsky-6; adim son_sahne $K $B/son_sahne.py $R/video $B/son_03.png $C/son_sahne
cd $R; adim uzak_yuz $V $B/uzak_yuz.py $R/video $C/uzak_yuz
adim derleme python3 $B/derleme.py $C/derleme $R/video
date -u > $C/BITTI
