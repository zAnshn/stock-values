#!/usr/bin/env bash
# Judging + scoring + analysis, run once over the completed condition data.
#
# Order matters: normalization assigns the blind labels that rubric and pairwise
# depend on, so `--mode all` must finish before analyze reads anything. The
# ground-truth scorer is independent of blinding (it needs full content, not a
# blinded skeleton) but is run before analyze because analyze aggregates it.
#
# Resumable: every stage skips work already present in its output JSONL.

set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
LOG=results/judging.log
# Measured serial throughput was 48.3 s/call -> ~16h41m for 1,244 calls. No 429s and
# no retries were observed at concurrency 1, so the run is latency-bound, not
# rate-limited, and parallelism converts close to linearly. 8 lands near ~2h.
CONC="${CONC:-8}"

echo "=== JUDGING START $(date -u +%FT%TZ) concurrency=$CONC ===" | tee -a $LOG

run_stage () {
  echo "" | tee -a $LOG
  echo "########## $1 ##########" | tee -a $LOG
  shift
  "$@" >> $LOG 2>&1
  RC=$?
  echo "-> exit $RC" | tee -a $LOG
  if [ $RC -eq 3 ]; then echo "!! AUTH FAILURE - run: claude setup-token" | tee -a $LOG; exit 3; fi
  if [ $RC -eq 2 ]; then echo "!! BUDGET CAP HIT - completed work preserved." | tee -a $LOG; exit 2; fi
  return 0
}

run_stage "JUDGE (normalize + rubric + pairwise + leakage)" $PY -m judge.judge --mode all --concurrency "$CONC"
run_stage "GROUND TRUTH SCORER"                             $PY -m judge.ground_truth_scorer --concurrency "$CONC"
run_stage "ANALYZE"                                         $PY -m judge.analyze
run_stage "HUMAN EVAL PACK"                                 $PY -m judge.make_human_eval

echo "" | tee -a $LOG
echo "=== JUDGING COMPLETE $(date -u +%FT%TZ) ===" | tee -a $LOG
wc -l results/raw/*.jsonl | tee -a $LOG
