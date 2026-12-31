#!/bin/bash
# dense4.sh NAME: all three parts one after the other, low priority
cd /tmp/claude-0/s/914143562866/scratchpad/work/three; source ../venv/bin/activate; export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2
for p in a b c; do nice -n 10 python dense4.py $1 $p > ../sweeps_$1_d$p.log 2>&1; done; grep -h "total\|Error\|error" ../sweeps_$1_d?.log
