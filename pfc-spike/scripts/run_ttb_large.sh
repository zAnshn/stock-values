#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
LOG=results/ttb_large.log
: > $LOG
echo "######## 1. Schwierigkeits-Labels (k=5, Sample-Uneinigkeit) ########" | tee -a $LOG
$PY -m scripts.label_difficulty --k 5 --concurrency 10 >> $LOG 2>&1
echo "-> exit $?" | tee -a $LOG
echo "######## 2. Cue-Extraktion + LOO-Validitaeten ########" | tee -a $LOG
$PY -m scripts.fit_ttb_large >> $LOG 2>&1
echo "-> exit $?" | tee -a $LOG
echo "######## FERTIG ########" | tee -a $LOG
