#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
LOG=results/g2_rerun2.log
: > $LOG
for S in qwen27b deepseekpro qwen24t; do
  echo "######## $S ########" | tee -a $LOG
  rm -f results/gates/$S/artifacts.jsonl
  $PY -m scripts.run_g2_gates --config configs_ladder/$S.yaml --concurrency 8 \
      --out results/gates/$S/artifacts.jsonl >> $LOG 2>&1
  echo "  $S exit $?" | tee -a $LOG
done
echo "=== RERUN2 COMPLETE ===" | tee -a $LOG
