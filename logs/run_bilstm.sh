#!/bin/bash
cd "$(dirname "$0")/.."
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for v in gold silver augmented; do
  [ -f reports/results/bilstm_$v.json ] && continue
  .venv/bin/python -u -m src.train_bilstm --variant $v > logs/bilstm_$v.log 2>&1
done
