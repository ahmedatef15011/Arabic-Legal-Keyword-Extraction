#!/bin/bash
cd "$(dirname "$0")/.."
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for v in gold silver augmented; do
  [ -f reports/results/bert-base-arabertv02_$v.json ] && continue
  .venv/bin/python -u -m src.train_bert --variant $v --batch-size 16 > logs/bert_$v.log 2>&1 \
  || { grep -q "OutOfMemory" logs/bert_$v.log && .venv/bin/python -u -m src.train_bert --variant $v --low-mem --batch-size 8 --accum 2 > logs/bert_$v.log 2>&1; }
done
