#!/usr/bin/env bash
# Expertise-reversal test: identical cases, identical prompts, weaker model.
# Staged by condition so the nested/paired design stays deterministic (DESIGN 10.5).
set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
OUT=results/raw_haiku/runs.jsonl
LOG=results/haiku_run.log
CONC="${CONC:-4}"
echo "=== HAIKU RUN START $(date -u +%FT%TZ) concurrency=$CONC ===" | tee -a $LOG
for TIER in S M H; do
  for CONDS in "C0,C1,C2" "C3" "C4"; do
    echo "########## TIER $TIER | $CONDS ##########" | tee -a $LOG
    $PY -m harness.runner --config config_haiku.yaml --tiers "$TIER" \
        --conditions "$CONDS" --samples 2 --concurrency "$CONC" --out "$OUT" >> $LOG 2>&1
    RC=$?; echo "-> exit $RC" | tee -a $LOG
    [ $RC -eq 3 ] && { echo "!! AUTH FAIL" | tee -a $LOG; exit 3; }
    [ $RC -eq 2 ] && { echo "!! CAP HIT" | tee -a $LOG; exit 2; }
  done
done
echo "=== HAIKU RUN COMPLETE $(date -u +%FT%TZ) ===" | tee -a $LOG
wc -l $OUT | tee -a $LOG
