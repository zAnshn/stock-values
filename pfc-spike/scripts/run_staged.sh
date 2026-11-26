#!/usr/bin/env bash
# Staged condition run.
#
# Two orderings matter here, and neither is cosmetic:
#
# 1. TIER ORDER  S -> H -> M.  Every §6 kill/confirm criterion is stated on Tier H,
#    so H runs second, not last. Tier M is the declared drop-candidate if rate
#    limits bite; a partial run then still supports a verdict.
#
# 2. CONDITION ORDER  C0,C1,C2 -> C3 -> C4  within each tier.  C3 and C4 reuse C2's
#    candidate set via the content-hash cache (the nested/paired design, DESIGN
#    §10.5). In one pooled scheduler the rungs RACE: C3 sometimes redraws its own
#    candidates and sometimes inherits C2's, making some cells paired and others
#    not. Staging makes the pairing deterministic. This is a correctness
#    requirement, not an optimisation.
#
# Resumable: every stage skips cells already present in results/raw/runs.jsonl,
# so re-running this script after an interruption costs nothing for completed work.

set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
CONC="${CONC:-6}"
LOG=results/full_run.log

echo "=== STAGED RUN START $(date -u +%FT%TZ) concurrency=$CONC ===" | tee -a $LOG

for TIER in S H M; do
  for CONDS in "C0,C1,C2" "C3" "C4"; do
    echo "" | tee -a $LOG
    echo "########## TIER $TIER | CONDITIONS $CONDS ##########" | tee -a $LOG
    $PY -m harness.runner --tiers "$TIER" --conditions "$CONDS" \
        --samples 2 --concurrency "$CONC" >> $LOG 2>&1
    RC=$?
    echo "-> exit $RC" | tee -a $LOG
    if [ $RC -eq 3 ]; then
      echo "!! AUTH FAILURE - stopping. Run: claude setup-token" | tee -a $LOG
      exit 3
    fi
    if [ $RC -eq 2 ]; then
      echo "!! BUDGET CAP HIT - stopping cleanly; completed work is preserved." | tee -a $LOG
      exit 2
    fi
  done
done

echo "" | tee -a $LOG
echo "=== STAGED RUN COMPLETE $(date -u +%FT%TZ) ===" | tee -a $LOG
$PY -m harness.runner --dry-run 2>&1 | tail -18 | tee -a $LOG
