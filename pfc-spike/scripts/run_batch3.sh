#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
PY=./.venv/Scripts/python.exe
LOG=results/batch3.log
: > $LOG
echo "######## G1 Flip-Probe: RDM, VFT ########" | tee -a $LOG
$PY -m scripts.run_g1_flip --config configs_ladder/llama70b.yaml \
    --procedures RDM,VFT --concurrency 8 --out results/g1_batch3/runs.jsonl >> $LOG 2>&1
echo "-> G1 exit $?" | tee -a $LOG
echo "######## G2 Gates: RDM, VFT ########" | tee -a $LOG
$PY -m scripts.run_g2_gates --config configs_ladder/llama70b.yaml \
    --procedures RDM,VFT --concurrency 8 --out results/g2_batch3/artifacts.jsonl >> $LOG 2>&1
echo "-> G2 exit $?" | tee -a $LOG
echo "######## FERTIG ########" | tee -a $LOG
