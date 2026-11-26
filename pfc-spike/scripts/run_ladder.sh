#!/usr/bin/env bash
# Capability ladder via OpenRouter. Same 18 cases, same prompts, same harness.
# Staged by condition per model so the nested/paired design stays deterministic.
set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
LOG=results/ladder_run.log
CONC="${CONC:-6}"
echo "=== LADDER START $(date -u +%FT%TZ) ===" | tee -a $LOG
for SLUG in llama8b phi4 gemma31b llama70b hermes70b gpt4omini; do
  CFG=configs_ladder/$SLUG.yaml
  OUT=results/ladder/$SLUG/runs.jsonl
  mkdir -p results/ladder/$SLUG
  echo "" | tee -a $LOG
  echo "################ MODEL $SLUG ################" | tee -a $LOG
  for CONDS in "C0,C1,C2" "C3" "C4"; do
    $PY -m harness.runner --config $CFG --conditions "$CONDS" --samples 1 \
        --concurrency "$CONC" --out "$OUT" >> $LOG 2>&1
    echo "  $SLUG $CONDS -> exit $?" | tee -a $LOG
  done
  echo "  $SLUG records: $(wc -l < $OUT)" | tee -a $LOG
done
echo "=== LADDER COMPLETE $(date -u +%FT%TZ) ===" | tee -a $LOG
