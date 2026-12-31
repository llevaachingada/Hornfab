#!/bin/bash
cd /tmp/claude-0/s/914143562866/scratchpad/work/three; source ../venv/bin/activate; export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2
python sweep3.py $1 lo > ../sweeps_$1_lo.log 2>&1 & python sweep3.py $1 hi > ../sweeps_$1_hi.log 2>&1 & wait; grep -h "total\|Error\|error" ../sweeps_$1_lo.log ../sweeps_$1_hi.log
