#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
LOG=results/batch2.log
: > $LOG
echo "=== G1 flip probe: PM, PT, DQ auf llama-3.3-70b ===" | tee -a $LOG
$PY -m scripts.run_g1_flip --config configs_ladder/llama70b.yaml \
    --procedures PM,PT,DQ --concurrency 8 --out results/g1_batch2/runs.jsonl >> $LOG 2>&1
echo "-> G1 exit $? ($(wc -l < results/g1_batch2/runs.jsonl) Zeilen)" | tee -a $LOG
echo "=== G2 gates: PM, PT, DQ ===" | tee -a $LOG
$PY -m scripts.run_g2_gates --config configs_ladder/llama70b.yaml \
    --procedures PM,PT,DQ --concurrency 8 --out results/g2_batch2/artifacts.jsonl >> $LOG 2>&1
echo "-> G2 exit $?" | tee -a $LOG
echo "=== BATCH2 COMPLETE ===" | tee -a $LOG
