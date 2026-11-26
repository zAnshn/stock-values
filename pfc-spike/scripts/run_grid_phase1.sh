#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
LOG=results/framework_grid.log
echo "=== GRID PHASE 1 START $(date -u +%FT%TZ) ===" | tee -a $LOG
$PY -m scripts.run_framework_grid --tiers high,medium,none --concurrency 6 >> $LOG 2>&1
echo "-> generation exit $?" | tee -a $LOG
echo "records: $(wc -l < results/framework_grid/runs.jsonl)" | tee -a $LOG
echo "=== GROUND TRUTH SCORING ===" | tee -a $LOG
$PY -m judge.ground_truth_scorer --runs results/framework_grid/runs.jsonl \
    --outdir results/framework_grid --concurrency 4 >> $LOG 2>&1
echo "-> scoring exit $?" | tee -a $LOG
echo "scores: $(wc -l < results/framework_grid/ground_truth_scores.jsonl)" | tee -a $LOG
echo "=== GRID PHASE 1 COMPLETE $(date -u +%FT%TZ) ===" | tee -a $LOG
