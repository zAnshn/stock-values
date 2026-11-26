#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
LOG=results/ladder_gt.log
echo "=== LADDER GT SCORING START $(date -u +%FT%TZ) ===" | tee -a $LOG
for SLUG in llama8b phi4 gemma31b llama70b hermes70b gpt4omini; do
  echo "#### $SLUG ####" | tee -a $LOG
  # scorer runs on the Claude sub (judge_a = opus) so numbers stay comparable to runs 001/002
  $PY -m judge.ground_truth_scorer --runs results/ladder/$SLUG/runs.jsonl \
      --outdir results/ladder/$SLUG --concurrency 4 >> $LOG 2>&1
  echo "  $SLUG -> exit $? ($(wc -l < results/ladder/$SLUG/ground_truth_scores.jsonl 2>/dev/null || echo 0) scores)" | tee -a $LOG
done
echo "=== LADDER GT SCORING COMPLETE $(date -u +%FT%TZ) ===" | tee -a $LOG
