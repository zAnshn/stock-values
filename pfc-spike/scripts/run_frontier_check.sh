#!/usr/bin/env bash
# FALSIFICATION TEST. The published finding says graded judgement collapses to a stock
# value. That was measured on Opus 5, Haiku 4.5 and open weights. If the newest frontier
# models do not show it, the phenomenon was a training-generation artifact and the paper
# needs a major caveat - or retraction of its generality claim.
# The three sharpest collapse measurements are re-run verbatim:
#   PM  probability elicitation   (was: 157/180 at exactly 0.8)
#   RDM effect elicitation        (was: HELPS chosen 0 times in 536)
#   RO  reversibility elicitation (was: PARTLY_REVERSIBLE on 36/36)
set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
LOG=results/frontier_check.log
: > $LOG
for S in deepseekv4 gpt5 gemini31pro fable5; do
  echo "################ $S ################" | tee -a $LOG
  mkdir -p results/frontier/$S
  $PY -m scripts.run_g2_gates --config configs_ladder/$S.yaml \
      --procedures PM,RDM,RO --samples 1 --perturb-n 4 --concurrency 6 \
      --out results/frontier/$S/artifacts.jsonl >> $LOG 2>&1
  echo "  $S exit $?" | tee -a $LOG
done
echo "=== FRONTIER CHECK COMPLETE ===" | tee -a $LOG
