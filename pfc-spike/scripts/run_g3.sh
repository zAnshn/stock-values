#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
LOG=results/g3.log
: > $LOG
echo "=== G3 GENERATION (llama-3.3-70b, 5 arms x 18 cases x 2 samples) ===" | tee -a $LOG
$PY -m scripts.run_g3_screen --concurrency 8 >> $LOG 2>&1
echo "-> gen exit $?  ($(wc -l < results/g3/runs.jsonl) rows)" | tee -a $LOG
echo "=== G3 GROUND-TRUTH SCORING ===" | tee -a $LOG
$PY -m judge.ground_truth_scorer --runs results/g3/runs.jsonl --outdir results/g3 \
    --concurrency 4 >> $LOG 2>&1
echo "-> score exit $?  ($(wc -l < results/g3/ground_truth_scores.jsonl 2>/dev/null || echo 0) rows)" | tee -a $LOG
echo "=== G3 COMPLETE ===" | tee -a $LOG
