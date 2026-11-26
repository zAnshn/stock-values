#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
LOG=results/g2_ladder.log
: > $LOG
for SLUG in gemma31b qwen27b mistralmed deepseekpro qwen24t; do
  echo "################ $SLUG ################" | tee -a $LOG
  mkdir -p results/gates/$SLUG
  $PY -m scripts.run_g2_gates --config configs_ladder/$SLUG.yaml --concurrency 6 \
      --out results/gates/$SLUG/artifacts.jsonl >> $LOG 2>&1
  grep -E "^(E1|E2|E4|  -->|RCF |RO )" $LOG | tail -14
done
echo "=== G2 LADDER COMPLETE ===" | tee -a $LOG
